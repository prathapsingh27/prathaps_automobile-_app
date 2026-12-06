"""Loads the built-in prototype catalogue + AI-generated guides."""
import json
import re
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
BASE_FILE = DATA_DIR / "prototypes.json"
GENERATED_FILE = DATA_DIR / "generated_prototypes.json"


def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "project"


def load_catalog():
    items = _read(BASE_FILE, [])
    generated = _read(GENERATED_FILE, [])
    for g in generated:
        g["generated"] = True
    return items + generated


def save_generated(guide):
    generated = _read(GENERATED_FILE, [])
    guide["id"] = f"ai-{slugify(guide.get('name', 'project'))}"
    guide["created"] = datetime.utcnow().isoformat(timespec="seconds")
    generated = [g for g in generated if g.get("id") != guide["id"]] + [guide]
    GENERATED_FILE.write_text(json.dumps(generated, indent=2), encoding="utf-8")
    return guide["id"]
