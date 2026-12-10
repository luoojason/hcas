"""Prof. Lan Wang's community-factor hierarchy and how step 2 follows it.

Prof. Shi (2026-12-10): use the sheet to recommend factors for the project area;
factors not on it are allowed; the higher the level the stronger its guidance,
the lower the level the more freedom the AI has.

Whether a factor came from the sheet, and from which level, is decided here from
the sheet itself, never taken on the model's word: the model only names the
sheet entry it used (locked to the sheet's own names), or none.
"""
from __future__ import annotations

import csv
from pathlib import Path

PATH = Path(__file__).with_name("data") / "community_factors_hierarchy.csv"
LEVELS = ("level0", "level1", "level2", "level3", "level4")
OTHER = "Other"


def _rows() -> list[dict]:
    with PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


ROWS = _rows()
# name -> level number. Each name sits at one level (pinned by a test).
NAME_LEVEL = {row[col]: n for n, col in enumerate(LEVELS) for row in ROWS}
DOMAINS = list(dict.fromkeys(row["level1"] for row in ROWS))
# name below level 0 -> its level-1 domain
_DOMAIN_OF = {row[col]: row["level1"] for row in ROWS for col in LEVELS[1:]}


def outline() -> str:
    """The hierarchy as an indented list with each entry's level."""
    lines, seen = [], set()
    for row in ROWS:
        path: tuple = ()
        for n, col in enumerate(LEVELS):
            path += (row[col],)
            if path not in seen:
                seen.add(path)
                lines.append(f"{'  ' * n}- [L{n}] {row[col]}")
    return "\n".join(lines)


def guidance() -> str:
    """The step-2 prompt section."""
    return (
        "FACTOR SHEET (from the research team; follow it by level — the higher the level, "
        "the more binding it is):\n"
        "- Levels 0 and 1 are the FRAME. Strong guidance: include at least one factor for "
        f"EVERY level-1 domain ({'; '.join(DOMAINS)}). If no available measure can represent "
        "a domain here, include the factor anyway as awaiting data.\n"
        "- Levels 2 and 3 are EXPECTED SUB-AREAS. Moderate guidance: cover them where they "
        "make sense for this area; leave one out only for a reason, and say so in the notes.\n"
        "- Level 4 entries are SUGGESTED INDICATORS. You are free to swap one for a measure "
        "that is better defined or better measured for this place (for example a US "
        "equivalent of an item written for China, such as community health service "
        "stations -> community health centres and clinics).\n"
        "- You MAY add factors that are not on the sheet when this community needs them. "
        "For each such factor leave `sheet_item` empty and say in its rationale why it is "
        "added beyond the sheet.\n"
        "For every factor: `sheet_item` is the exact sheet entry it comes from (the most "
        "specific one that still describes it; if you swapped a level-4 indicator, name its "
        "level-3 entry), or empty when it is not on the sheet. `domain` is the level-1 "
        f"domain it belongs under, or \"{OTHER}\".\n\n" + outline()
    )


def annotate(factors: list) -> list:
    """Tag each factor in place: `origin` ('factor_sheet' | 'ai_added') and, for a
    sheet factor, `sheet_level`. A factor without a `sheet_item` key at all (saved
    before the sheet existed) is left untagged."""
    for f in factors or []:
        if "sheet_item" not in f:
            continue
        item = f.get("sheet_item") or ""
        level = NAME_LEVEL.get(item)
        f.pop("sheet_level", None)
        if level is None:
            f["origin"], f["sheet_item"] = "ai_added", ""
        else:
            f["origin"], f["sheet_level"] = "factor_sheet", level
            f["domain"] = _DOMAIN_OF.get(item) or f.get("domain") or OTHER
    return factors


def missing_domains(factors: list) -> list[str]:
    have = {f.get("domain") for f in factors or []}
    return [d for d in DOMAINS if d not in have]


def tag(f: dict) -> str:
    """Short label for the report; "" for an untagged factor."""
    if f.get("origin") == "factor_sheet":
        return f"from factor sheet (L{f.get('sheet_level')})"
    if f.get("origin") == "ai_added":
        return "AI-added"
    return ""
