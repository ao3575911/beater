"""Export sessions, lyrics, and audio."""

from __future__ import annotations

import json
import shutil
import wave
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn


def export_session_json(session: dict, dest: Path, console: Optional[Console] = None) -> Path:
    console = console or Console()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w") as f:
        json.dump(session, f, indent=2)
    console.print(f"[green]✓ Session JSON → {dest}[/green]")
    return dest


def export_lyrics(session: dict, dest: Path, fmt: str = "txt",
                  console: Optional[Console] = None) -> Optional[Path]:
    console = console or Console()
    text = session.get("lyrics_text", "")
    lp = session.get("lyrics_path")
    if not text and lp and Path(lp).exists():
        text = Path(lp).read_text()
    if not text:
        console.print("[yellow]No lyrics in session.[/yellow]")
        return None

    dest.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "md":
        header = (f"# {session.get('name', 'Untitled')}\n\n"
                  f"BPM: {session.get('bpm', '?')} | Key: {session.get('key', '?')}\n\n---\n\n")
        dest.write_text(header + text)
    else:
        dest.write_text(text)
    console.print(f"[green]✓ Lyrics → {dest}[/green]")
    return dest


def _load_wav_array(path: Path):
    """Load WAV as numpy float32 array."""
    import numpy as np
    with wave.open(str(path), "r") as f:
        raw = f.readframes(f.getnframes())
        sr = f.getframerate()
        n_ch = f.getnchannels()
        sampwidth = f.getsampwidth()
    dtype = {1: np.int8, 2: np.int16, 4: np.int32}.get(sampwidth, np.int16)
    data = np.frombuffer(raw, dtype=dtype).astype(np.float32)
    if n_ch == 2:
        data = data[::2]
    return data / 32767.0, sr


def _write_wav(path: Path, samples, sr: int) -> None:
    import numpy as np
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = np.clip(samples, -1.0, 1.0)
    data = (samples * 32767).astype(np.int16)
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(data.tobytes())


def export_audio_mixdown(session: dict, dest: Path,
                         console: Optional[Console] = None) -> Optional[Path]:
    """Mix beat + recordings into a single WAV."""
    try:
        import numpy as np
    except ImportError:
        if console:
            console.print("[red]numpy required for audio export[/red]")
        return None
    console = console or Console()

    with Progress(SpinnerColumn(), TextColumn("{task.description}"),
                  console=console) as prog:
        task = prog.add_task("Mixing down…", total=None)

        from beater.core.beat_library import find as find_beat, resolve_path
        beat_name = session.get("active_beat")
        beat_samples = None
        sr = 44100

        if beat_name:
            b = find_beat(beat_name)
            if b:
                bp = resolve_path(b)
                if bp and bp.exists():
                    beat_samples, sr = _load_wav_array(bp)

        all_tracks = []
        if beat_samples is not None:
            all_tracks.append(beat_samples)

        for rec_path in session.get("recordings", []):
            rp = Path(rec_path)
            if rp.exists():
                try:
                    arr, _ = _load_wav_array(rp)
                    all_tracks.append(arr)
                except Exception:
                    pass

        if not all_tracks:
            console.print("[yellow]No audio to export.[/yellow]")
            return None

        max_len = max(len(t) for t in all_tracks)
        mixed = np.zeros(max_len)
        for t in all_tracks:
            mixed[:len(t)] += t

        peak = np.max(np.abs(mixed))
        if peak > 0:
            mixed = mixed / peak * 0.9

        _write_wav(dest, mixed, sr)
        prog.remove_task(task)

    console.print(f"[green]✓ Mixdown → {dest}[/green]")
    return dest


def export_stems(session: dict, dest_dir: Path,
                 console: Optional[Console] = None) -> list[Path]:
    """Export separate stem files."""
    console = console or Console()
    dest_dir.mkdir(parents=True, exist_ok=True)
    exported: list[Path] = []

    from beater.core.beat_library import find as find_beat, resolve_path
    beat_name = session.get("active_beat")
    if beat_name:
        b = find_beat(beat_name)
        if b:
            bp = resolve_path(b)
            if bp and bp.exists():
                stem = dest_dir / f"beat_{bp.name}"
                shutil.copy2(str(bp), str(stem))
                console.print(f"[green]✓ Beat stem → {stem.name}[/green]")
                exported.append(stem)

    for i, rec_path in enumerate(session.get("recordings", []), 1):
        rp = Path(rec_path)
        if rp.exists():
            stem = dest_dir / f"vocal_{i:02d}_{rp.name}"
            shutil.copy2(str(rp), str(stem))
            console.print(f"[green]✓ Vocal stem → {stem.name}[/green]")
            exported.append(stem)

    return exported
