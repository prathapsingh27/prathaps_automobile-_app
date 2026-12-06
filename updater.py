"""Auto-updater: asks Gemini (with Google Search grounding) for newly introduced
robots / automobile prototypes and stores them in data/updates.json."""
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path

import gemini_client as gc

UPDATES_FILE = Path(__file__).resolve().parent / "updates.json"
_lock = threading.Lock()
_state = {"running": False, "error": None}

ITEM_SCHEMA = """[{
  "name": "model name",
  "category": "Robot" or "Automobile",
  "maker": "company / lab",
  "year": "year or month announced",
  "why_it_matters": "1-2 sentences",
  "student_project_idea": "a small-scale project students could build inspired by it"
}]"""


def load_updates():
    try:
        return json.loads(UPDATES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"last_checked": None, "items": []}


def is_due(days):
    last = load_updates().get("last_checked")
    if not last:
        return True
    try:
        return datetime.utcnow() - datetime.fromisoformat(last) > timedelta(days=days)
    except Exception:
        return True


def refresh_updates(api_key, model):
    today = datetime.utcnow().strftime("%B %d, %Y")
    research = gc._generate(
        api_key,
        model,
        f"Today is {today}. Search the web and list the 8 most notable NEW robots "
        "(humanoid, industrial, educational, mobile) and NEW automobile / EV / "
        "autonomous-vehicle models or prototypes introduced or unveiled in roughly the "
        "last 90 days. For each give the name, maker, date, and key technology.",
        search=True,
    )
    structured = gc._generate(
        api_key,
        model,
        f"From these notes:\n{research.text}\n\nReturn ONLY a JSON array matching:\n{ITEM_SCHEMA}",
        json_mode=True,
    )
    new_items = gc.parse_json(structured.text)
    sources = gc._sources(research)

    with _lock:
        data = load_updates()
        known = {i["name"].lower() for i in data["items"]}
        stamp = datetime.utcnow().isoformat(timespec="seconds")
        for it in new_items:
            if it.get("name") and it["name"].lower() not in known:
                it["discovered"] = stamp
                data["items"].insert(0, it)
        data["items"] = data["items"][:60]
        data["last_checked"] = stamp
        data["sources"] = sources
        UPDATES_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return len(new_items)


def start_background_refresh(api_key, model):
    """Non-blocking refresh so the UI never waits on the network."""
    if _state["running"]:
        return False

    def _job():
        _state.update(running=True, error=None)
        try:
            refresh_updates(api_key, model)
        except Exception as e:  # keep the app alive on any API failure
            _state["error"] = str(e)
        finally:
            _state["running"] = False

    threading.Thread(target=_job, daemon=True).start()
    return True


def status():
    return dict(_state)
