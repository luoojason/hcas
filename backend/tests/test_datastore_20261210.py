"""Prof. Shi 2026-12-10: a reopened project loads its data from local storage."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from backend import datastore, hcas


def test_keep_downloads_once_then_reads_the_saved_copy(tmp_path):
    calls = []

    def fetch():
        calls.append(1)
        return {"n": len(calls)}

    with datastore.project_data(tmp_path):
        assert datastore.keep("k", fetch) == {"n": 1}
    with datastore.project_data(tmp_path):
        assert datastore.keep("k", fetch) == {"n": 1}
    with datastore.project_data(tmp_path, refresh=True):
        assert datastore.keep("k", fetch) == {"n": 2}
    assert len(calls) == 2


def test_geodata_round_trips(tmp_path):
    g = gpd.GeoDataFrame({"GEOID": ["060372187021"], "POP100": [5]},
                         geometry=[box(0, 0, 1, 1)], crs="EPSG:4326")
    with datastore.project_data(tmp_path):
        datastore.keep("units", lambda: g)
        back = datastore.keep("units", lambda: pytest.fail("went online"))
    assert list(back["GEOID"]) == ["060372187021"] and back.crs.to_epsg() == 4326


def test_failed_downloads_are_never_saved_and_never_erase_a_copy(tmp_path):
    def down():
        raise OSError("offline")

    with datastore.project_data(tmp_path):
        assert datastore.keep("p", lambda: None, ok=lambda v: v is not None) is None
        assert datastore.keep("p", lambda: 7, ok=lambda v: v is not None) == 7
    with datastore.project_data(tmp_path, refresh=True):
        assert datastore.keep("p", down) == 7
        assert datastore.keep("p", lambda: None, ok=lambda v: v is not None) == 7


def test_outside_a_project_nothing_is_saved(tmp_path):
    assert datastore.keep("k", lambda: 1) == 1
    assert not list(tmp_path.iterdir())


def test_a_shared_cache_hit_is_copied_into_the_project():
    bbox = (-1.0, -1.0, 2.0, 2.0)
    g = gpd.GeoDataFrame({"a": ["x"]}, geometry=[box(0, 0, 1, 1)], crs="EPSG:4326")
    hcas._save_fetched_layer("first", "parking", bbox, g)
    assert hcas._cached_layer("second", "parking", bbox)[1] == "shared"
    for f in (hcas.LAYER_CACHE_DIR / "_shared" / "parking").iterdir():
        f.unlink()                                  # the shared copy expires
    gdf, kind = hcas._cached_layer("second", "parking", bbox)
    assert kind == "fetched" and len(gdf) == 1
