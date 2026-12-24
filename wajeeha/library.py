"""Each generation lives in its own folder:  <output>/<timestamp>_<slug>/  (program.py, meta.json, models, frames)."""
import json
import shutil
import time
from pathlib import Path

from .prompts import slugify


def new_job_dir(root: str, title: str) -> Path:
    p = Path(root) / (time.strftime("%Y%m%d-%H%M%S") + "_" + slugify(title))
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_meta(job_dir: Path, meta: dict):
    (job_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def list_entries(root: str):
    out = []
    base = Path(root)
    if not base.exists():
        return out
    for d in sorted(base.iterdir(), reverse=True):
        mf = d / "meta.json"
        if d.is_dir() and mf.exists():
            try:
                meta = json.loads(mf.read_text(encoding="utf-8"))
                meta["_dir"] = str(d)
                out.append(meta)
            except Exception:
                pass
    return out


def delete_entry(job_dir: str):
    shutil.rmtree(job_dir, ignore_errors=True)
