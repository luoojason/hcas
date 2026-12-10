"""Prof. Shi 2026-12-10: step 2 follows Prof. Wang's factor hierarchy."""
import jsonschema

from backend import factor_sheet, hcas, kg


def _factor(sheet_item="", domain="Other", metric="needs_data", name="x"):
    return {"factor": name, "metric": metric, "rationale": "r", "data_needed": "d",
            "sheet_item": sheet_item, "domain": domain}


def _full_cover():
    return [_factor(d, d, name=d) for d in factor_sheet.DOMAINS]


def test_sheet_is_complete_and_names_sit_at_one_level():
    assert len(factor_sheet.ROWS) == 37
    assert len(factor_sheet.DOMAINS) == 9
    names = [n for col in factor_sheet.LEVELS for n in dict.fromkeys(r[col] for r in factor_sheet.ROWS)]
    assert len(names) == len(set(names))


def test_level_comes_from_the_sheet_not_from_the_model():
    f = [_factor("Air Pollution", "Other"),
         _factor("Ambient ozone (O3) concentration"),
         _factor("", "Other")]
    f[0]["sheet_level"] = 4
    f[2]["origin"] = "factor_sheet"
    factor_sheet.annotate(f)
    assert (f[0]["origin"], f[0]["sheet_level"], f[0]["domain"]) == ("factor_sheet", 2, "Chemical Pollution")
    assert f[1]["sheet_level"] == 4
    assert f[2]["origin"] == "ai_added" and "sheet_level" not in f[2]
    assert factor_sheet.tag(f[0]) == "from factor sheet (L2)"
    assert factor_sheet.tag(f[2]) == "AI-added"


def test_old_factors_stay_untagged():
    f = [{"factor": "x", "metric": "far", "rationale": "r"}]
    factor_sheet.annotate(f)
    assert factor_sheet.tag(f[0]) == "" and "origin" not in f[0]


def test_prompt_and_schema_carry_the_hierarchy():
    for text in (hcas._STEP2_SYSTEM, hcas._REVISE_SYSTEM):
        assert "[L4] Ambient fine particulate matter (PM2.5) concentration" in text
        assert "include at least one factor for EVERY level-1 domain" in text
    ok = {"factors": [_factor("Walking", "Active Travel")], "notes": ""}
    jsonschema.validate(ok, hcas._STEP2_SCHEMA)
    bad = {"factors": [_factor("Invented heading", "Active Travel")], "notes": ""}
    assert not jsonschema.Draft202012Validator(hcas._STEP2_SCHEMA).is_valid(bad)


def _project():
    return {"id": "p", "meta": {"title": "t"},
            "steps": [{"step": 1, "ai_draft": {"place_name": "West Adams"}, "human_final": None}]}


def test_step2_asks_again_when_a_domain_is_missing(monkeypatch):
    replies = [{"factors": _full_cover()[:3], "notes": ""}, {"factors": _full_cover(), "notes": ""}]
    prompts = []

    def llm(system, prompt, schema, model=None):
        prompts.append(prompt)
        return replies[len(prompts) - 1], {}

    monkeypatch.setattr(hcas, "_llm_structured", llm)
    monkeypatch.setattr(kg, "enabled", lambda: False)
    draft, _, _ = hcas._run_step_2(_project())
    assert len(prompts) == 2 and "Blue-Green Spaces" in prompts[1]
    assert draft["factor_sheet"]["domains_missing"] == []
    assert all(f["origin"] == "factor_sheet" for f in draft["factors"])


def test_step2_uses_the_knowledgebase_when_there_is_one(monkeypatch):
    seen = {}

    def llm(system, prompt, schema, model=None):
        seen["system"] = system
        return {"factors": _full_cover(), "notes": ""}, {}

    answer = kg.KGAnswer(question="q", answer="Evidence about parks.", method="local",
                         version="v2", answer_language="en", duration_seconds=3,
                         source_documents=[{"title": "Paper A"}])
    monkeypatch.setattr(hcas, "_llm_structured", llm)
    monkeypatch.setattr(kg, "enabled", lambda: True)
    monkeypatch.setattr(kg, "query", lambda *a, **k: answer)
    draft, _, _ = hcas._run_step_2(_project())
    assert "Evidence about parks." in seen["system"]
    assert draft["knowledgebase"]["source_documents"] == ["Paper A"]


def test_revision_tags_what_it_adds(monkeypatch):
    monkeypatch.setattr(hcas, "_llm_structured", lambda *a, **k: (
        {"add": [_factor("", "Other", name="Poverty", metric="poverty_rate")],
         "remove": [], "note": ""}, {}))
    out = hcas.revise_factors({"factors": []}, "add poverty")
    assert out["artifact"]["factors"][0]["origin"] == "ai_added"
