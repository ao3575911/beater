"""Import samples, sessions, and lyrics."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.prompt import Prompt

AUDIO_EXTS = {".wav", ".mp3", ".flac", ".ogg", ".aiff", ".m4a"}


def import_path(path: Path, console: Optional[Console] = None) -> bool:
    console = console or Console()
    if not path.exists():
        console.print(f"[red]File not found: {path}[/red]")
        return False

    ext = path.suffix.lower()

    if ext in AUDIO_EXTS:
        return _import_audio(path, console)
    elif ext == ".json":
        return _import_session(path, console)
    elif ext in {".txt", ".md"}:
        return _import_lyrics(path, console)
    else:
        console.print(f"[yellow]Unsupported file type: {ext}[/yellow]")
        return False


def _import_audio(path: Path, console: Console) -> bool:
    from beater.core.beat_library import add_beat, _CATEGORIES

    console.print(f"[bold]Importing audio:[/bold] {path.name}")
    name = Prompt.ask("  Beat name", default=path.stem)
    category = Prompt.ask(
        "  Category",
        choices=list(_CATEGORIES),
        default="custom",
    )
    bpm_str = Prompt.ask("  BPM (leave blank to auto-detect)", default="")
    bpm = float(bpm_str) if bpm_str.strip() else None
    tags_str = Prompt.ask("  Tags (comma-separated)", default="")
    tags = [t.strip() for t in tags_str.split(",") if t.strip()]

    beat = add_beat(path, name, category=category, bpm=bpm, tags=tags)
    console.print(f"[green]✓ Added:[/green] {beat['name']} ({beat['category']}, {beat['bpm']} BPM)")
    return True


def _import_session(path: Path, console: Console) -> bool:
    from beater.core import session as sess

    try:
        with open(path) as f:
            data = json.load(f)
    except Exception as exc:
        console.print(f"[red]Invalid session JSON: {exc}[/red]")
        return False

    name = data.get("name", path.stem)
    dest = sess._session_path(name)
    if dest.exists():
        overwrite = Prompt.ask(
            f"  Session '{name}' already exists. Overwrite?",
            choices=["y", "n"], default="n"
        )
        if overwrite != "y":
            return False
    shutil.copy2(str(path), str(dest))
    console.print(f"[green]✓ Session imported:[/green] {name}")
    return True


def _import_lyrics(path: Path, console: Console) -> bool:
    from beater.utils.config import get

    drafts = Path(get("drafts_path"))
    drafts.mkdir(parents=True, exist_ok=True)
    dest = drafts / path.name
    shutil.copy2(str(path), str(dest))
    console.print(f"[green]✓ Lyrics imported:[/green] {dest}")
    return True


def import_directory(dir_path: Path, console: Optional[Console] = None) -> int:
    """Bulk import all audio files from a directory."""
    console = console or Console()
    count = 0
    audio_files = [p for p in dir_path.rglob("*") if p.suffix.lower() in AUDIO_EXTS]
    if not audio_files:
        console.print("[yellow]No audio files found.[/yellow]")
        return 0
    console.print(f"Found [bold]{len(audio_files)}[/bold] audio file(s).")
    for p in audio_files:
        if _import_audio(p, console):
            count += 1
    return count
