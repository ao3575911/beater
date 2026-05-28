"""Main CLI — all commands and subcommands."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

console = Console()


def _boot():
    from beater.utils.config import bootstrap
    bootstrap()


def _err(msg: str) -> None:
    console.print(f"[red]Error:[/red] {msg}")
    sys.exit(1)


# ── root ──────────────────────────────────────────────────────────────────────

@click.group(invoke_without_command=True,
             context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option("1.0.0", prog_name="beater")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Beater — terminal-native hip hop / rap production toolkit.

    Run without arguments to open the interactive dashboard.
    """
    _boot()
    if ctx.invoked_subcommand is None:
        from beater.app import BeaterDashboard
        BeaterDashboard().run()


# ── metronome ─────────────────────────────────────────────────────────────────

@main.group("metronome", invoke_without_command=True)
@click.option("--bpm", "-b", default=None, type=float, help="BPM (40–240).")
@click.option("--time-sig", "-t", default="4/4", show_default=True)
@click.option("--count-in", "-c", default=0, type=int, show_default=True)
@click.pass_context
def metronome(ctx: click.Context, bpm, time_sig, count_in) -> None:
    """Metronome and tap tempo tools. Runs directly if no subcommand given."""
    if ctx.invoked_subcommand is None:
        _boot()
        from beater.utils.config import get
        from beater.core.metronome import TerminalMetronome
        m = TerminalMetronome(bpm=bpm or get("default_bpm"),
                              time_sig=time_sig, count_in=count_in)
        m.run_interactive()


@metronome.command("tap")
def metro_tap() -> None:
    """Detect BPM by tapping Enter on the beat. q to finish."""
    _boot()
    from beater.core.metronome import tap_tempo_interactive
    tap_tempo_interactive()


# ── beat ──────────────────────────────────────────────────────────────────────

@main.group("beat")
def beat_group():
    """Browse, preview, and manage the beat library."""


@beat_group.command("list")
@click.option("--category", "-c", default=None, help="Filter by category.")
@click.option("--favorites", "-f", is_flag=True, default=False)
def beat_list(category, favorites) -> None:
    """List all beats in the library."""
    _boot()
    from beater.core.beat_library import all_beats, render_table
    beats = all_beats()
    if category:
        beats = [b for b in beats if b.get("category", "").lower() == category.lower()]
    if favorites:
        beats = [b for b in beats if b.get("favorite")]
    console.print(render_table(beats))
    console.print(f"[dim]{len(beats)} beat(s)[/dim]")


@beat_group.command("play")
@click.argument("name")
@click.option("--loop/--no-loop", default=True, show_default=True)
def beat_play(name: str, loop: bool) -> None:
    """Preview a beat. Press Enter or Ctrl+C to stop."""
    _boot()
    from beater.core.beat_library import play_beat, find, stop_beat
    from beater.audio import engine as audio
    beat = find(name)
    if beat is None:
        _err(f"Beat not found: {name}")
    console.print(f"[bold]Playing:[/bold] {beat['name']}  "
                  f"[dim]{beat.get('bpm', '?')} BPM · {beat.get('key', '?')}[/dim]")
    console.print("[dim]Press Enter to stop…[/dim]")
    ch = play_beat(name, loop=loop)
    if ch is None:
        console.print("[yellow]Audio engine unavailable.[/yellow]")
        return
    try:
        input()
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        stop_beat(ch)
        audio.stop_all()


@beat_group.command("search")
@click.argument("query")
def beat_search(query: str) -> None:
    """Search beats by name, tag, category, or BPM."""
    _boot()
    from beater.core.beat_library import search, render_table
    results = search(query)
    if not results:
        console.print(f"[yellow]No results for '{query}'[/yellow]")
        return
    console.print(render_table(results))
    console.print(f"[dim]{len(results)} result(s)[/dim]")


@beat_group.command("add")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--name", "-n", default=None)
@click.option("--category", "-c", default="custom", show_default=True)
@click.option("--bpm", "-b", default=None, type=float)
@click.option("--key", "-k", default="?")
@click.option("--tags", "-t", default="", help="Comma-separated tags.")
def beat_add(path, name, category, bpm, key, tags) -> None:
    """Import an audio file into the beat library."""
    _boot()
    from beater.core.beat_library import add_beat
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    beat = add_beat(path, name or path.stem, category=category,
                    bpm=bpm, key=key, tags=tag_list)
    console.print(f"[green]✓ Added:[/green] [bold]{beat['name']}[/bold] "
                  f"({beat['category']}, {beat.get('bpm', '?')} BPM)")


@beat_group.command("info")
@click.argument("name")
def beat_info(name: str) -> None:
    """Show full metadata for a beat."""
    _boot()
    from beater.core.beat_library import find
    from rich.table import Table
    beat = find(name)
    if beat is None:
        _err(f"Beat not found: {name}")
    t = Table(title=f"Beat: {beat['name']}", border_style="cyan", show_header=False)
    t.add_column("Field", style="bold cyan")
    t.add_column("Value")
    for k, v in beat.items():
        t.add_row(k, str(v))
    console.print(t)


@beat_group.command("fav")
@click.argument("name")
def beat_fav(name: str) -> None:
    """Toggle favorite on a beat."""
    _boot()
    from beater.core.beat_library import toggle_favorite
    new_state = toggle_favorite(name)
    console.print(f"{'★' if new_state else '☆'} {name}")


# ── write ─────────────────────────────────────────────────────────────────────

@main.command("write")
@click.option("--title", "-t", default="Untitled", show_default=True)
@click.option("--template", default=None,
              type=click.Choice(["verse", "hook", "freestyle", "full"]))
@click.option("--session", "-s", default=None, help="Attach to a saved session.")
@click.option("--export", "-e", default=None, type=click.Path(path_type=Path))
def write_cmd(title, template, session, export) -> None:
    """Open the full-screen lyric notepad. Ctrl+S saves · Esc / Ctrl+Q to quit."""
    _boot()
    from beater.core.notepad import open_notepad
    from beater.utils.config import get

    existing = ""
    bpm = get("default_bpm")
    if session:
        from beater.core.session import load
        s = load(session)
        if s:
            existing = s.get("lyrics_text", "")
            bpm = s.get("bpm", bpm)
            if title == "Untitled":
                title = s.get("name", title)

    result = open_notepad(title=title, template=template, bpm=bpm,
                          existing_text=existing, session_name=session)
    if result is None:
        return

    if session:
        from beater.core.session import load, save as sess_save
        s = load(session)
        if s:
            s["lyrics_text"] = result
            sess_save(s)
            console.print(f"[green]Lyrics saved to session '{session}'[/green]")

    if export:
        export.parent.mkdir(parents=True, exist_ok=True)
        export.write_text(result)
        console.print(f"[green]Exported → {export}[/green]")


# ── adlib ─────────────────────────────────────────────────────────────────────

@main.group("adlib")
def adlib_group():
    """Catalog, trigger, and record ad-libs."""


@adlib_group.command("list")
def adlib_list() -> None:
    """Show all ad-libs."""
    _boot()
    from beater.core.adlib_lib import all_adlibs, render_table
    console.print(render_table(all_adlibs()))


@adlib_group.command("play")
@click.argument("name")
def adlib_play(name: str) -> None:
    """Trigger an ad-lib."""
    _boot()
    import time
    from beater.core.adlib_lib import play_adlib, find
    a = find(name)
    if a is None:
        _err(f"Ad-lib not found: {name}")
    console.print(f"► [bold]{a['name']}[/bold]")
    ch = play_adlib(name)
    if ch:
        time.sleep(a.get("duration", 1.0) + 0.1)
    else:
        console.print("[yellow]Audio unavailable.[/yellow]")


@adlib_group.command("record")
@click.argument("name")
@click.option("--duration", "-d", default=5.0, show_default=True, type=float)
def adlib_record(name: str, duration: float) -> None:
    """Record a new ad-lib from the microphone."""
    _boot()
    from beater.core.adlib_lib import record_adlib
    adlib = record_adlib(name, duration=duration)
    if adlib:
        console.print(f"[green]✓ Recorded:[/green] [bold]{adlib['name']}[/bold]")


@adlib_group.command("tag")
@click.argument("name")
@click.argument("tag")
def adlib_tag(name: str, tag: str) -> None:
    """Add a tag to an ad-lib."""
    _boot()
    from beater.core.adlib_lib import tag_adlib
    if tag_adlib(name, tag):
        console.print(f"[green]Tagged '{name}' with '{tag}'[/green]")
    else:
        _err(f"Ad-lib not found: {name}")


@adlib_group.command("live")
@click.option("--beat", "-b", default=None, help="Beat to loop in background.")
def adlib_live(beat) -> None:
    """Live trigger mode — press 1-9 to fire ad-libs."""
    _boot()
    from beater.core.adlib_lib import live_trigger_mode
    live_trigger_mode(beat_name=beat)


# ── tune ──────────────────────────────────────────────────────────────────────

@main.command("tune")
@click.argument("input_file", type=click.Path(exists=True, path_type=Path))
@click.option("--shift", "-s", default=None, type=float, help="Semitone shift.")
@click.option("--key", "-k", default=None, help="Key for auto-tune (e.g. Am, C#).")
@click.option("--amount", "-a", default=0.8, show_default=True, type=float,
              help="Correction amount 0.0–1.0.")
@click.option("--style", default="natural", show_default=True,
              type=click.Choice(["natural", "hard"]))
@click.option("--output", "-o", default=None, type=click.Path(path_type=Path))
@click.option("--graph/--no-graph", default=False)
def tune_cmd(input_file, shift, key, amount, style, output, graph) -> None:
    """Apply pitch shift or auto-tune to a WAV file."""
    _boot()
    from beater.core import tuner

    if graph:
        tuner.show_pitch_graph(input_file, console)

    if shift is not None:
        result = tuner.shift_pitch(input_file, semitones=shift, output_path=output)
        if result:
            console.print(f"[green]✓ Shifted {shift:+.0f} st → {result}[/green]")
        else:
            _err("Pitch shift failed — install librosa: pip install librosa")
    elif key is not None:
        result = tuner.apply_autotune(input_file, key=key, amount=amount,
                                      style=style, output_path=output)
        if result:
            console.print(f"[green]✓ Auto-tuned to {key} ({style}) → {result}[/green]")
        else:
            _err("Auto-tune failed — install librosa: pip install librosa")
    else:
        console.print("[yellow]Specify --shift or --key. See --help.[/yellow]")


# ── session ───────────────────────────────────────────────────────────────────

@main.group("session")
def session_group():
    """Save, load, and manage project sessions."""


@session_group.command("list")
def session_list() -> None:
    """List all saved sessions."""
    _boot()
    from beater.core.session import list_sessions, get_active_name
    from rich.table import Table
    sessions = list_sessions()
    active = get_active_name()
    if not sessions:
        console.print("[dim]No sessions yet. Try: beater session save my_track[/dim]")
        return
    t = Table(title="Sessions", border_style="cyan")
    t.add_column("", width=2)
    t.add_column("Name", style="bold white")
    t.add_column("BPM", justify="right", style="green")
    t.add_column("Key", style="magenta")
    t.add_column("Beat", style="yellow")
    t.add_column("Modified", style="dim")
    for s in sessions:
        marker = "►" if s.get("name") == active else ""
        t.add_row(marker, s.get("name", ""), str(s.get("bpm", "")),
                  s.get("key", ""), s.get("active_beat") or "—",
                  s.get("modified", "")[:10])
    console.print(t)


@session_group.command("save")
@click.argument("name")
@click.option("--bpm", "-b", default=None, type=int)
@click.option("--key", "-k", default=None)
@click.option("--beat", default=None, help="Set the active beat.")
@click.option("--notes", "-n", default="")
def session_save(name, bpm, key, beat, notes) -> None:
    """Save or update a session."""
    _boot()
    from beater.core.session import load, new_session, save, set_active
    from beater.utils.config import get
    s = load(name)
    if s:
        if bpm: s["bpm"] = bpm
        if key: s["key"] = key
        if beat: s["active_beat"] = beat
        if notes: s["notes"] = notes
    else:
        s = new_session(name, bpm=bpm or get("default_bpm"),
                        key=key or get("default_key"))
        if beat: s["active_beat"] = beat
        s["notes"] = notes
    path = save(s)
    set_active(name)
    console.print(f"[green]✓ Session saved:[/green] [bold]{name}[/bold]")


@session_group.command("load")
@click.argument("name")
def session_load(name: str) -> None:
    """Load a session and set it as active."""
    _boot()
    from beater.core.session import load, set_active
    from rich.table import Table
    s = load(name)
    if s is None:
        _err(f"Session not found: {name}")
    set_active(name)
    t = Table(title=f"Session: {name}", border_style="cyan", show_header=False)
    t.add_column("Field", style="bold cyan", width=14)
    t.add_column("Value")
    for field in ("name", "bpm", "key", "time_sig", "active_beat", "notes", "modified"):
        v = s.get(field)
        if v:
            t.add_row(field, str(v))
    lyric_lines = len(s.get("lyrics_text", "").splitlines())
    if lyric_lines:
        t.add_row("lyrics", f"{lyric_lines} lines")
    console.print(t)
    console.print(f"[green]✓ Active session: '{name}'[/green]")


@session_group.command("delete")
@click.argument("name")
@click.confirmation_option(prompt="Delete this session?")
def session_delete(name: str) -> None:
    """Delete a session permanently."""
    _boot()
    from beater.core.session import delete
    if delete(name):
        console.print(f"[green]✓ Deleted:[/green] {name}")
    else:
        _err(f"Session not found: {name}")


# ── import ────────────────────────────────────────────────────────────────────

@main.command("import")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
def import_cmd(path: Path) -> None:
    """Import audio files, sessions (.json), or lyrics (.txt/.md)."""
    _boot()
    from beater.io.importer import import_path, import_directory
    if path.is_dir():
        count = import_directory(path, console)
        console.print(f"[green]✓ Imported {count} file(s)[/green]")
    else:
        import_path(path, console)


# ── export ────────────────────────────────────────────────────────────────────

@main.command("export")
@click.option("--session", "-s", "session_name", required=True,
              help="Session name to export.")
@click.option("--format", "-f", "fmt", default="json",
              type=click.Choice(["json", "txt", "md"]))
@click.option("--audio", "do_audio", is_flag=True, default=False)
@click.option("--stems", "do_stems", is_flag=True, default=False)
@click.option("--lyrics", "do_lyrics", is_flag=True, default=False)
@click.option("--output", "-o", default=None, type=click.Path(path_type=Path))
def export_cmd(session_name, fmt, do_audio, do_stems, do_lyrics, output) -> None:
    """Export a session (JSON, lyrics, audio mixdown, or stems)."""
    _boot()
    from beater.core.session import load
    from beater.io.exporter import (export_session_json, export_lyrics,
                                     export_audio_mixdown, export_stems)
    s = load(session_name)
    if s is None:
        _err(f"Session not found: {session_name}")

    base = output or Path(f"./{session_name}")

    if not any([do_audio, do_stems, do_lyrics]):
        dest = base.with_suffix(".json")
        export_session_json(s, dest, console)
        return

    if do_lyrics:
        ext = ".md" if fmt == "md" else ".txt"
        dest = output or Path(f"./{session_name}_lyrics{ext}")
        export_lyrics(s, dest, fmt=fmt, console=console)
    if do_audio:
        dest = output or Path(f"./{session_name}_mixdown.wav")
        export_audio_mixdown(s, dest, console)
    if do_stems:
        dest_dir = output or Path(f"./{session_name}_stems")
        export_stems(s, dest_dir, console)


# ── config ────────────────────────────────────────────────────────────────────

@main.group("config")
def config_group():
    """Manage Beater settings."""


@config_group.command("list")
def config_list() -> None:
    """Show all configuration values."""
    _boot()
    from beater.utils.config import load_config
    from rich.table import Table
    cfg = load_config()
    t = Table(title="Configuration", border_style="cyan", show_header=True)
    t.add_column("Key", style="bold cyan")
    t.add_column("Value")
    for k, v in sorted(cfg.items()):
        t.add_row(k, str(v))
    console.print(t)


@config_group.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str) -> None:
    """Set a configuration value."""
    _boot()
    from beater.utils.config import set_value, DEFAULTS
    if key not in DEFAULTS:
        console.print(f"[yellow]Unknown key: '{key}'[/yellow]")
        return
    orig = DEFAULTS[key]
    if isinstance(orig, int):
        value = int(value)
    elif isinstance(orig, float):
        value = float(value)
    set_value(key, value)
    console.print(f"[green]✓ {key} = {value}[/green]")


@config_group.command("reset")
@click.confirmation_option(prompt="Reset all settings to defaults?")
def config_reset() -> None:
    """Reset all settings to defaults."""
    _boot()
    from beater.utils.config import reset
    reset()
    console.print("[green]✓ Config reset.[/green]")
