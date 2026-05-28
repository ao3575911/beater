"""Session save / load / management."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from beater.utils import config as cfg

log = logging.getLogger(__name__)


def _sessions_dir() -> Path:
    return Path(cfg.get("sessions_path"))


def _session_path(name: str) -> Path:
    return _sessions_dir() / f"{name}.json"


_ACTIVE_FILE = Path.home() / ".config" / "beater" / "active_session.json"

TEMPLATE = {
    "name": "",
    "created": "",
    "modified": "",
    "bpm": 90,
    "key": "Am",
    "time_sig": "4/4",
    "active_beat": None,
    "lyrics_text": "",
    "lyrics_path": None,
    "recordings": [],
    "adlibs_used": [],
    "notes": "",
}


def new_session(name: str, bpm: int = 90, key: str = "Am") -> dict:
    now = datetime.now(timezone.utc).isoformat()
    return {**TEMPLATE, "name": name, "created": now, "modified": now,
            "bpm": bpm, "key": key}


def save(session: dict) -> Path:
    _sessions_dir().mkdir(parents=True, exist_ok=True)
    session["modified"] = datetime.now(timezone.utc).isoformat()
    path = _session_path(session["name"])
    with open(path, "w") as f:
        json.dump(session, f, indent=2)
    return path


def load(name: str) -> Optional[dict]:
    path = _session_path(name)
    if not path.exists():
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        log.error("Failed to load session %s: %s", name, exc)
        return None


def delete(name: str) -> bool:
    path = _session_path(name)
    if path.exists():
        path.unlink()
        return True
    return False


def list_sessions() -> list[dict]:
    d = _sessions_dir()
    if not d.exists():
        return []
    sessions = []
    for p in sorted(d.glob("*.json")):
        try:
            with open(p) as f:
                s = json.load(f)
            sessions.append(s)
        except Exception:
            pass
    return sessions


def set_active(name: str) -> None:
    _ACTIVE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(_ACTIVE_FILE, "w") as f:
        json.dump({"active": name}, f)


def get_active() -> Optional[dict]:
    if not _ACTIVE_FILE.exists():
        return None
    try:
        with open(_ACTIVE_FILE) as f:
            data = json.load(f)
        name = data.get("active")
        if name:
            return load(name)
    except Exception:
        pass
    return None


def get_active_name() -> Optional[str]:
    if not _ACTIVE_FILE.exists():
        return None
    try:
        with open(_ACTIVE_FILE) as f:
            return json.load(f).get("active")
    except Exception:
        return None


def update_field(name: str, field: str, value) -> bool:
    s = load(name)
    if s is None:
        return False
    s[field] = value
    save(s)
    return True
