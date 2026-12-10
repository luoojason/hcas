"""Move one saved project, with its collected data, between HCAS installs.

    python -m tools.project_bundle export <project id> west-adams.zip
    python -m tools.project_bundle import west-adams.zip

Uses the install's own HCAS_DB and HCAS_USER_DATA. Importing keeps the project
id and refuses to overwrite a project that already exists.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

from backend import hcas

TABLES = ("projects", "artifacts", "maps", "ai_history")


def export(pid: str, out: Path) -> None:
    hcas.get_project(pid)                                    # KeyError if unknown
    rows = {}
    with hcas._conn(hcas.DB_PATH) as conn:
        for t in TABLES:
            col = "id" if t == "projects" else "project_id"
            found = conn.execute(f"SELECT * FROM {t} WHERE {col} = ? OR {col} = ?",
                                 (pid, f"{pid}:base")).fetchall()
            rows[t] = [dict(r) for r in found]
    folder = hcas._user_data_root() / pid
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project.json", json.dumps({"id": pid, "rows": rows}))
        for f in sorted(folder.rglob("*")):
            if f.is_file():
                zf.write(f, f"files/{f.relative_to(folder).as_posix()}")


def load(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        doc = json.loads(zf.read("project.json"))
        pid, rows = doc["id"], doc["rows"]
        if not pid.isalnum():
            raise ValueError("bad project id in bundle")
        folder = (hcas._user_data_root() / pid).resolve()
        with hcas._conn(hcas.DB_PATH) as conn:
            if conn.execute("SELECT 1 FROM projects WHERE id = ?", (pid,)).fetchone():
                raise ValueError(f"project {pid} already exists here")
            for t in TABLES:
                for row in rows.get(t, []):
                    if t == "ai_history":
                        row.pop("id", None)                  # numbered locally
                    if row.get("id" if t == "projects" else "project_id") not in (pid, f"{pid}:base"):
                        raise ValueError("bundle holds rows of another project")
                    cols = [c for c in row if c.isidentifier()]
                    conn.execute(f"INSERT INTO {t} ({', '.join(cols)}) VALUES "
                                 f"({', '.join('?' * len(cols))})", [row[c] for c in cols])
        for name in zf.namelist():
            if not name.startswith("files/") or name.endswith("/"):
                continue
            target = (folder / name[len("files/"):]).resolve()
            if folder not in target.parents:
                raise ValueError(f"unsafe path in bundle: {name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(name))
    return pid


if __name__ == "__main__":
    if sys.argv[1:2] == ["export"] and len(sys.argv) == 4:
        export(sys.argv[2], Path(sys.argv[3]))
        print("saved", sys.argv[3])
    elif sys.argv[1:2] == ["import"] and len(sys.argv) == 3:
        print("imported project", load(Path(sys.argv[2])))
    else:
        raise SystemExit(__doc__)
