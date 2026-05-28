"""Pitch shift and auto-tune tools."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from rich.console import Console

log = logging.getLogger(__name__)


def shift_pitch(input_path: Path, semitones: float,
                output_path: Optional[Path] = None) -> Optional[Path]:
    from beater.audio.processor import pitch_shift
    if output_path is None:
        output_path = input_path.parent / f"tuned_{input_path.stem}_shift{semitones:+.0f}{input_path.suffix}"
    result = pitch_shift(input_path, output_path, semitones)
    return result


def apply_autotune(input_path: Path, key: str = "Am",
                   amount: float = 0.8, style: str = "natural",
                   output_path: Optional[Path] = None) -> Optional[Path]:
    from beater.audio.processor import autotune
    if output_path is None:
        tag = f"tuned_{input_path.stem}_{key}_{style}"
        output_path = input_path.parent / f"{tag}{input_path.suffix}"
    result = autotune(input_path, output_path, key=key, amount=amount, style=style)
    return result


def show_pitch_graph(input_path: Path, console: Optional[Console] = None) -> None:
    """Print ASCII pitch contour to terminal."""
    from beater.audio.processor import get_pitch_contour
    console = console or Console()
    contour = get_pitch_contour(input_path)
    if not contour:
        console.print("[yellow]No pitch data (librosa required)[/yellow]")
        return

    width = min(80, len(contour))
    step = max(1, len(contour) // width)
    samples = contour[::step][:width]
    freqs = [f for _, f in samples]
    if not freqs:
        return

    min_f, max_f = min(freqs), max(freqs)
    height = 12
    rows: list[list[str]] = [[" "] * len(samples) for _ in range(height)]

    for x, f in enumerate(freqs):
        if max_f > min_f:
            y = int((f - min_f) / (max_f - min_f) * (height - 1))
        else:
            y = height // 2
        y = height - 1 - y  # flip
        rows[y][x] = "▄"

    console.print(f"\n[bold]Pitch contour[/bold] — {input_path.name}")
    console.print(f"[dim]{max_f:.0f} Hz (top) → {min_f:.0f} Hz (bottom)[/dim]")
    for row in rows:
        console.print("".join(row))
    console.print()
