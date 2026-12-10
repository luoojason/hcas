"""Everything a project collected from online sources, kept with the project.

Prof. Shi (2026-12-10): store the data locally, so a reopened project loads it
from local storage instead of collecting it again. Map layers already had their
own cache (hcas._cached_layer); this covers every other download: Census
boundaries and populations, county profile, CDC, County Health Rankings and EPA
tables, health outcomes.

Use: inside `with project_data(folder, refresh):`, wrap an online call in
`keep(key, fetch)`. The first call downloads and saves; later calls read the
saved copy, with no expiry. `refresh=True` downloads again and replaces it, and
keeps the old copy if the download fails. Outside a project (`keep` with no
active folder) the call simply goes online.
"""
from __future__ import annotations

import json
import logging
import os
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

logger = logging.getLogger(__name__)

_active: ContextVar = ContextVar("hcas_datastore", default=None)
_MISS = object()


@contextmanager
def project_data(folder: Path, refresh: bool = False):
    token = _active.set((Path(folder), bool(refresh)))
    try:
        yield
    finally:
        _active.reset(token)


def refreshing() -> bool:
    ctx = _active.get()
    return bool(ctx and ctx[1])


def _load(folder: Path, key: str):
    try:
        gpkg, js = folder / f"{key}.gpkg", folder / f"{key}.json"
        if gpkg.exists():
            import geopandas as gpd

            return gpd.read_file(gpkg)
        if js.exists():
            return json.loads(js.read_text(encoding="utf-8"))
    except Exception as exc:  # an unreadable copy costs a download, nothing more
        logger.warning(f"saved data {key} unreadable: {exc!r}")
    return _MISS


def _save(folder: Path, key: str, value) -> None:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if hasattr(value, "to_file"):
            path = folder / f"{key}.gpkg"
            tmp = folder / f"{key}.tmp.gpkg"
            value.to_file(tmp, driver="GPKG")
        else:
            path = folder / f"{key}.json"
            tmp = folder / f"{key}.tmp"
            tmp.write_text(json.dumps(value), encoding="utf-8")
        os.replace(tmp, path)
    except Exception as exc:  # a full or read-only disk must not fail the step
        logger.warning(f"could not save {key} with the project: {exc!r}")


def keep(key: str, fetch, ok=None):
    """The saved value for `key`, else `fetch()`. A result `ok` rejects (a failed
    or empty download) is returned but never saved."""
    ctx = _active.get()
    if ctx is None:
        return fetch()
    folder, refresh = ctx
    if not refresh:
        hit = _load(folder, key)
        if hit is not _MISS:
            return hit
    started = time.time()
    try:
        value = fetch()
    except Exception:
        old = _load(folder, key)
        if old is _MISS:
            raise
        logger.warning(f"download of {key} failed; using the saved copy")
        return old
    if ok is None or ok(value):
        _save(folder, key, value)
        logger.info(f"collected {key} online in {time.time() - started:.1f}s")
        return value
    old = _load(folder, key)
    return value if old is _MISS else old
