"""Ad-lib library: catalog, playback, recording."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from beater.audio import engine as audio
from beater.utils.config import get_package_data_dir, get

log = logging.getLogger(__name__)


def _builtin_path() -> Path:
    return get_package_data_dir() / "adlibs" / "library.json"


def _user_path() -> Path:
    return Path(get("adlibs_path")) / "library.json"


def _load_builtin() -> list[dict]:
    p = _builtin_path()
    if not p.exists():
        return []
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return []


def _load_user() -> list[dict]:
    p = _user_path()
    if not p.exists():
        return []
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return []


def _save_user(adlibs: list[dict]) -> None:
    p = _user_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w") as f:
        json.dump(adlibs, f, indent=2)


def all_adlibs() -> list[dict]:
    return _load_builtin() + _load_user()


def find(name_or_id: str) -> Optional[dict]:
    for a in all_adlibs():
        if a.get("id") == name_or_id or a.get("name", "").lower() == name_or_id.lower():
            return a
    return None


def _resolve_path(adlib: dict) -> Optional[Path]:
    rel = adlib.get("path", "")
    pkg = get_package_data_dir() / rel
    if pkg.exists():
        return pkg
    p = Path(rel)
    if p.exists():
        return p
    return None


def play_adlib(name_or_id: str) -> Optional[object]:
    a = find(name_or_id)
    if a is None:
        return None
    path = _resolve_path(a)
    if path is None:
        return None
    return audio.play(path, loop=False)


def record_adlib(name: str, duration: float = 5.0) -> Optional[dict]:
    from beater.audio.recorder import record_to_file
    from rich.console import Console
    console = Console()

    dest = Path(get("adlibs_path")) / f"{name}.wav"
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = record_to_file(dest, duration, console=console)
    if result is None:
        return None

    adlib_id = name.lower().replace(" ", "_")
    try:
        import wave
        with wave.open(str(dest)) as wf:
            dur = round(wf.getnframes() / wf.getframerate(), 2)
    except Exception:
        dur = duration

    adlib = {
        "id": adlib_id,
        "name": name,
        "path": str(dest),
        "tags": [],
        "duration": dur,
    }
    user_adlibs = _load_user()
    # Replace if same id
    user_adlibs = [a for a in user_adlibs if a.get("id") != adlib_id]
    user_adlibs.append(adlib)
    _save_user(user_adlibs)
    return adlib


def tag_adlib(name_or_id: str, tag: str) -> bool:
    user_adlibs = _load_user()
    for a in user_adlibs:
        if a.get("id") == name_or_id or a.get("name", "").lower() == name_or_id.lower():
            if tag not in a.get("tags", []):
                a.setdefault("tags", []).append(tag)
            _save_user(user_adlibs)
            return True
    # Copy builtin + tag
    adlib = find(name_or_id)
    if adlib:
        adlib = dict(adlib)
        adlib.setdefault("tags", []).append(tag)
        user_adlibs.append(adlib)
        _save_user(user_adlibs)
        return True
    return False


def render_table(adlibs: Optional[list[dict]] = None):
    from rich.table import Table
    adlibs = adlibs if adlibs is not None else all_adlibs()
    table = Table(title="Ad-Lib Library", border_style="magenta",
                  show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim", width=12)
    table.add_column("Name", style="bold white", width=14)
    table.add_column("Tags", style="yellow", width=24)
    table.add_column("Duration", justify="right", style="dim", width=9)
    for a in adlibs:
        table.add_row(
            a.get("id", ""),
            a.get("name", ""),
            ", ".join(a.get("tags", [])),
            f"{a.get('duration', 0):.2f}s",
        )
    return table


def live_trigger_mode(beat_name: Optional[str] = None) -> None:
    """Press 1-9 keys to trigger ad-libs, optionally over a beat."""
    import sys
    import time
    import threading
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table

    console = Console()
    adlibs = all_adlibs()[:9]
    beat_channel = None

    if beat_name:
        from beater.core.beat_library import play_beat
        beat_channel = play_beat(beat_name, loop=True)

    table = Table(border_style="dim")
    table.add_column("Key")
    table.add_column("Ad-Lib")
    table.add_column("Tags")
    for i, a in enumerate(adlibs, 1):
        table.add_row(str(i), a.get("name", ""), ", ".join(a.get("tags", [])))

    console.print(Panel(table, title="[bold magenta]AD-LIB TRIGGER MODE[/bold magenta]"))
    console.print("[dim]Press 1-9 to trigger · q to quit[/dim]\n")

    try:
        import tty
        import termios
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        tty.setraw(fd)
        use_raw = True
    except Exception:
        use_raw = False

    try:
        while True:
            if use_raw:
                ch = sys.stdin.read(1)
            else:
                ch = input()[:1] if sys.stdin.isatty() else "q"
            if ch == "q":
                break
            if ch.isdigit():
                idx = int(ch) - 1
                if 0 <= idx < len(adlibs):
                    a = adlibs[idx]
                    play_adlib(a.get("id", ""))
                    console.print(f"  ► {a.get('name', '')}")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        if use_raw:
            try:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
            except Exception:
                pass
        if beat_channel:
            audio.stop_channel(beat_channel)
    console.print("\n[dim]Exited trigger mode.[/dim]")
