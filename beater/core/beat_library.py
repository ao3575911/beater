"""Beat library: catalog, browse, preview, manage."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Optional

from beater.audio import engine as audio
from beater.utils.config import get_package_data_dir, get
from beater.utils.helpers import format_duration

log = logging.getLogger(__name__)

_CATEGORIES = {"trap", "boom_bap", "drill", "lofi", "custom"}


def _library_path() -> Path:
    return get_package_data_dir() / "beats" / "library.json"


def _user_library_path() -> Path:
    return Path(get("library_path")) / "beats.json"


def _load_builtin() -> list[dict]:
    p = _library_path()
    if not p.exists():
        return []
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return []


def _load_user() -> list[dict]:
    p = _user_library_path()
    if not p.exists():
        return []
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return []


def _save_user(beats: list[dict]) -> None:
    p = _user_library_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w") as f:
        json.dump(beats, f, indent=2)


def all_beats() -> list[dict]:
    return _load_builtin() + _load_user()


def find(name_or_id: str) -> Optional[dict]:
    for b in all_beats():
        if b.get("id") == name_or_id or b.get("name", "").lower() == name_or_id.lower():
            return b
    return None


def resolve_path(beat: dict) -> Optional[Path]:
    rel = beat.get("path", "")
    # Try package data first
    pkg = get_package_data_dir() / rel
    if pkg.exists():
        return pkg
    # Try absolute / user library
    p = Path(rel)
    if p.exists():
        return p
    user_lib = Path(get("library_path"))
    p2 = user_lib / rel
    if p2.exists():
        return p2
    return None


def play_beat(name_or_id: str, loop: bool = True) -> Optional[object]:
    beat = find(name_or_id)
    if beat is None:
        return None
    path = resolve_path(beat)
    if path is None:
        log.warning("Audio file missing for beat %s", name_or_id)
        return None
    return audio.play(path, loop=loop)


def stop_beat(channel) -> None:
    audio.stop_channel(channel)


def search(query: str) -> list[dict]:
    q = query.lower()
    results = []
    for b in all_beats():
        if (q in b.get("name", "").lower()
                or q in b.get("category", "").lower()
                or any(q in t.lower() for t in b.get("tags", []))
                or q in str(b.get("bpm", ""))):
            results.append(b)
    # Also support BPM range like "130-150"
    if "-" in q:
        parts = q.split("-")
        try:
            lo, hi = float(parts[0]), float(parts[1])
            for b in all_beats():
                bpm = b.get("bpm", 0)
                if lo <= bpm <= hi and b not in results:
                    results.append(b)
        except ValueError:
            pass
    return results


def add_beat(path: Path, name: str, category: str = "custom",
             bpm: Optional[float] = None, key: str = "?",
             tags: Optional[list[str]] = None) -> dict:
    """Import a beat file into the user library."""
    from beater.audio.processor import detect_bpm
    user_beats = _load_user()
    lib_path = Path(get("library_path")) / "beats" / category
    lib_path.mkdir(parents=True, exist_ok=True)

    dest = lib_path / path.name
    if path != dest:
        shutil.copy2(str(path), str(dest))

    if bpm is None:
        bpm = detect_bpm(dest) or 0

    beat_id = f"{category}_{len(user_beats):04d}"
    import time as _time
    duration = 0.0
    try:
        import wave
        with wave.open(str(dest)) as wf:
            duration = wf.getnframes() / wf.getframerate()
    except Exception:
        pass

    beat = {
        "id": beat_id,
        "name": name,
        "path": str(dest),
        "category": category,
        "tags": tags or [],
        "bpm": bpm,
        "key": key,
        "duration": round(duration, 2),
        "favorite": False,
    }
    user_beats.append(beat)
    _save_user(user_beats)
    return beat


def toggle_favorite(name_or_id: str) -> bool:
    user_beats = _load_user()
    for b in user_beats:
        if b.get("id") == name_or_id or b.get("name", "").lower() == name_or_id.lower():
            b["favorite"] = not b.get("favorite", False)
            _save_user(user_beats)
            return b["favorite"]
    # Builtin beats: copy to user library with toggled favorite
    beat = find(name_or_id)
    if beat:
        beat = dict(beat)
        beat["favorite"] = not beat.get("favorite", False)
        user_beats.append(beat)
        _save_user(user_beats)
        return beat["favorite"]
    return False


def render_table(beats: Optional[list[dict]] = None):
    """Return a Rich Table of beats."""
    from rich.table import Table
    from rich.text import Text

    beats = beats if beats is not None else all_beats()
    table = Table(title="Beat Library", border_style="cyan",
                  show_header=True, header_style="bold cyan", expand=True)
    table.add_column("ID", style="dim", max_width=12, no_wrap=True)
    table.add_column("Name", style="bold white", max_width=16, no_wrap=True)
    table.add_column("Cat", style="yellow", max_width=9, no_wrap=True)
    table.add_column("BPM", justify="right", style="green", max_width=4, no_wrap=True)
    table.add_column("Key", style="magenta", max_width=4, no_wrap=True)
    table.add_column("Tags / notes", style="dim")

    for b in beats:
        fav = " ★" if b.get("favorite") else ""
        tags = ", ".join(b.get("tags", []))
        dur = format_duration(b.get("duration", 0))
        table.add_row(
            b.get("id", ""),
            b.get("name", ""),
            b.get("category", ""),
            str(b.get("bpm", "")),
            b.get("key", ""),
            f"{tags}  [{dur}]{fav}",
        )
    return table
