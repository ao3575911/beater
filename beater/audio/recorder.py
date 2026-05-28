"""Microphone recording via sounddevice + soundfile."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

try:
    import sounddevice as sd
    import soundfile as sf
    import numpy as np
    _SD = True
except ImportError:
    _SD = False
    log.warning("sounddevice/soundfile not available — recording disabled")

SR = 44100
_recording: Optional[threading.Thread] = None
_stop_event: Optional[threading.Event] = None
_chunks: list = []


def record_to_file(path: Path | str, duration: float, sr: int = SR,
                   console=None) -> Optional[Path]:
    """Record `duration` seconds and save to `path`. Returns path or None."""
    if not _SD:
        if console:
            console.print("[red]sounddevice not installed — recording unavailable[/red]")
        return None
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if console:
        console.print(f"[yellow]Recording {duration}s…[/yellow] Hit Ctrl+C to abort")
    try:
        data = sd.rec(int(duration * sr), samplerate=sr, channels=1, dtype="float32")
        sd.wait()
        sf.write(str(path), data, sr)
        if console:
            console.print(f"[green]Saved → {path}[/green]")
        return path
    except Exception as exc:
        log.error("Recording failed: %s", exc)
        if console:
            console.print(f"[red]Recording failed: {exc}[/red]")
        return None


def list_devices() -> list[dict]:
    if not _SD:
        return []
    try:
        devs = sd.query_devices()
        result = []
        for i, d in enumerate(devs):
            if d.get("max_input_channels", 0) > 0:
                result.append({"id": i, "name": d["name"]})
        return result
    except Exception:
        return []
