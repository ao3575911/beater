"""Metronome engine with tap tempo and visual tick."""

from __future__ import annotations

import logging
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from beater.utils.config import get_package_data_dir
from beater.utils.helpers import bpm_from_taps, parse_time_sig
from beater.audio import engine as audio

log = logging.getLogger(__name__)


class Metronome:
    """Thread-based metronome with click audio and live visual."""

    def __init__(self, bpm: float = 90, time_sig: str = "4/4",
                 count_in: int = 0) -> None:
        self.bpm = max(40.0, min(240.0, float(bpm)))
        self.beats_per_bar, self.beat_unit = parse_time_sig(time_sig)
        self.count_in = count_in
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._beat_count = 0
        self._lock = threading.Lock()
        data = get_package_data_dir()
        self._click = data / "click.wav"
        self._accent = data / "accent_click.wav"

    @property
    def beat_interval(self) -> float:
        return 60.0 / self.bpm

    def start(self) -> None:
        self._stop.clear()
        self._beat_count = 0
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        count_in_beats = self.count_in * self.beats_per_bar
        beat = 0
        next_time = time.perf_counter()

        while not self._stop.is_set():
            now = time.perf_counter()
            drift = next_time - now
            if drift > 0:
                time.sleep(drift)

            is_count_in = beat < count_in_beats
            is_accent = (beat % self.beats_per_bar) == 0

            if is_accent:
                audio.play(self._accent)
            else:
                audio.play(self._click)

            with self._lock:
                if not is_count_in:
                    self._beat_count += 1
                    actual_beat = self._beat_count
                else:
                    actual_beat = -(count_in_beats - beat)

            self._on_beat(actual_beat, is_accent, is_count_in)

            beat += 1
            next_time += self.beat_interval

    def _on_beat(self, beat: int, accent: bool, count_in: bool) -> None:
        pass  # subclasses or callbacks override


class TerminalMetronome(Metronome):
    """Metronome with Rich live display in terminal."""

    def run_interactive(self) -> None:
        from rich.console import Console
        from rich.live import Live
        from rich.text import Text
        from rich.panel import Panel

        console = Console()
        self._display_beat = 0
        self._display_accent = False
        self._display_count_in = False

        def _on_beat(beat, accent, count_in):
            self._display_beat = beat
            self._display_accent = accent
            self._display_count_in = count_in

        self._on_beat = _on_beat

        def render():
            beat = self._display_beat
            accent = self._display_accent
            count_in = self._display_count_in

            if count_in:
                bar_num = "COUNT IN"
                color = "yellow"
            else:
                bar_num = f"Bar {((beat - 1) // self.beats_per_bar) + 1}"
                color = "bright_green" if accent else "green"

            beat_in_bar = ((beat - 1) % self.beats_per_bar) + 1 if beat > 0 else 0

            # Beat grid
            grid = ""
            for b in range(1, self.beats_per_bar + 1):
                if b == beat_in_bar and not count_in:
                    grid += f"[bold {color}] ● [/bold {color}]"
                else:
                    grid += "[dim] ○ [/dim]"

            bpm_display = f"{self.bpm:.0f} BPM"
            sig_display = f"{self.beats_per_bar}/{self.beat_unit}"

            content = Text.assemble(
                (f"  {bpm_display}  {sig_display}  {bar_num}\n\n", "bold white"),
                ("  ", ""),
            )

            return Panel(
                f"{content.plain}  {grid}\n\n  [dim]Press Ctrl+C or q to stop[/dim]",
                title="[bold cyan]BEATER METRONOME[/bold cyan]",
                border_style=color,
            )

        console.print(f"[bold]Metronome starting at [cyan]{self.bpm:.0f} BPM[/cyan] "
                      f"[{self.beats_per_bar}/{self.beat_unit}][/bold]")
        if self.count_in:
            console.print(f"[yellow]Count-in: {self.count_in} bar(s)[/yellow]")

        self.start()
        try:
            with Live(render(), console=console, refresh_per_second=24,
                      screen=False) as live:
                while not self._stop.is_set():
                    live.update(render())
                    time.sleep(0.04)
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()
        console.print("\n[dim]Metronome stopped.[/dim]")


def tap_tempo_interactive() -> Optional[float]:
    """Interactive tap tempo: user presses Enter, returns BPM."""
    from rich.console import Console
    console = Console()
    console.print("[bold cyan]TAP TEMPO[/bold cyan]")
    console.print("Press [bold]Enter[/bold] on the beat (4+ taps), then [bold]q + Enter[/bold] to finish.\n")
    taps: list[float] = []
    while True:
        try:
            line = input()
        except (EOFError, KeyboardInterrupt):
            break
        if line.strip().lower() == "q":
            break
        taps.append(time.perf_counter())
        if len(taps) >= 2:
            bpm = bpm_from_taps(taps)
            if bpm:
                console.print(f"  [green]~{bpm:.1f} BPM[/green] ({len(taps)} taps)")
    if len(taps) >= 2:
        bpm = bpm_from_taps(taps)
        if bpm:
            console.print(f"\n[bold green]Final BPM: {bpm:.1f}[/bold green]")
            return bpm
    console.print("[yellow]Need at least 2 taps.[/yellow]")
    return None
