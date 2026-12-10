import pytest

from backend import hcas
from tools import project_bundle


def test_a_project_and_its_data_move_to_another_install(tmp_path, monkeypatch):
    monkeypatch.setattr(hcas, "DB_PATH", tmp_path / "a.db")
    pid = hcas.create_project("Move me", "39", "049")
    data = hcas.LAYER_CACHE_DIR / pid / "data"
    data.mkdir(parents=True)
    (data / "table_chr.json").write_text("{}")
    project_bundle.export(pid, tmp_path / "p.zip")

    monkeypatch.setattr(hcas, "DB_PATH", tmp_path / "b.db")
    monkeypatch.setattr(hcas, "LAYER_CACHE_DIR", tmp_path / "other")
    assert project_bundle.load(tmp_path / "p.zip") == pid
    assert hcas.get_project(pid)["meta"]["title"] == "Move me"
    assert (tmp_path / "other" / pid / "data" / "table_chr.json").exists()
    with pytest.raises(ValueError):
        project_bundle.load(tmp_path / "p.zip")
