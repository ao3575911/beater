"""Interactive Textual dashboard — launched by `beater` with no arguments."""

from __future__ import annotations

from typing import Optional


class BeaterDashboard:
    """Wrapper that launches the Textual dashboard."""

    def run(self) -> None:
        try:
            self._run_textual()
        except ImportError:
            self._run_rich_fallback()

    def _run_textual(self) -> None:
        from textual.app import App, ComposeResult
        from textual.binding import Binding
        from textual.widgets import (
            Header, Footer, Static, DataTable, Button, Label
        )
        from textual.containers import Container, Horizontal, Vertical
        from textual import on

        from beater.core.session import list_sessions, get_active_name
        from beater.core.beat_library import all_beats
        from beater.utils.config import get

        class BeatDashApp(App):
            CSS = """
            Screen {
                layout: vertical;
                background: $background;
            }
            #header-bar {
                height: 3;
                background: $panel;
                padding: 1 2;
                border-bottom: solid $primary;
            }
            #nav {
                height: 3;
                background: $panel-darken-1;
                padding: 0 1;
                layout: horizontal;
            }
            #main {
                height: 1fr;
                padding: 1 2;
            }
            #footer-bar {
                height: 1;
                background: $panel;
                color: $text-muted;
                padding: 0 2;
            }
            Button {
                margin: 0 1;
                min-width: 12;
            }
            Button:focus {
                border: tall $accent;
            }
            .welcome-text {
                color: $text;
                padding: 1 0;
            }
            .section-title {
                color: $accent;
                text-style: bold;
                padding: 0 0 1 0;
            }
            .recent-item {
                color: $text-muted;
                padding: 0 2;
            }
            """

            BINDINGS = [
                Binding("q", "quit", "Quit"),
                Binding("b", "show_beats", "Beats"),
                Binding("w", "open_write", "Write"),
                Binding("m", "open_metronome", "Metronome"),
                Binding("a", "show_adlibs", "Ad-Libs"),
                Binding("s", "show_sessions", "Sessions"),
            ]

            def compose(self) -> ComposeResult:
                yield Header()
                yield Static(
                    "[bold cyan]BEATER[/bold cyan] v1.0.0   "
                    "[dim]│[/dim]   "
                    f"[dim]Session: {get_active_name() or 'none'}[/dim]",
                    id="header-bar"
                )
                with Horizontal(id="nav"):
                    yield Button("Beats [b]", id="btn-beats", variant="default")
                    yield Button("Write [w]", id="btn-write", variant="default")
                    yield Button("Metronome [m]", id="btn-metro", variant="default")
                    yield Button("Ad-Libs [a]", id="btn-adlibs", variant="default")
                    yield Button("Sessions [s]", id="btn-sessions", variant="default")
                yield Container(self._home_content(), id="main")
                yield Static("[dim]q quit · b beats · w write · m metro · a ad-libs · s sessions[/dim]",
                             id="footer-bar")
                yield Footer()

            def _home_content(self):
                sessions = list_sessions()
                beats = all_beats()
                recent = sessions[-3:][::-1]
                recent_lines = "\n".join(
                    f"  • [bold]{s['name']}[/bold]  [dim]{s.get('bpm', '?')} BPM, {s.get('key', '?')}[/dim]"
                    for s in recent
                ) or "  [dim](no sessions yet)[/dim]"
                beat_count = len(beats)
                content = (
                    "[bold white]Welcome to Beater.[/bold white]  "
                    "Your terminal hip hop studio.\n\n"
                    "[bold]Quick Actions:[/bold]\n"
                    "  • Press [cyan]b[/cyan] for Beat Library\n"
                    "  • Press [cyan]w[/cyan] to open Notepad\n"
                    "  • Press [cyan]m[/cyan] for Metronome\n"
                    "  • Press [cyan]a[/cyan] for Ad-Libs\n"
                    "  • Press [cyan]s[/cyan] for Sessions\n"
                    f"  • [dim]{beat_count} beats in library[/dim]\n\n"
                    "[bold]Recent Sessions:[/bold]\n" + recent_lines
                )
                return Static(content)

            @on(Button.Pressed, "#btn-beats")
            def _beats(self): self.action_show_beats()

            @on(Button.Pressed, "#btn-write")
            def _write(self): self.action_open_write()

            @on(Button.Pressed, "#btn-metro")
            def _metro(self): self.action_open_metronome()

            @on(Button.Pressed, "#btn-adlibs")
            def _adlibs(self): self.action_show_adlibs()

            @on(Button.Pressed, "#btn-sessions")
            def _sessions(self): self.action_show_sessions()

            def action_show_beats(self) -> None:
                from beater.core.beat_library import all_beats
                self.exit(result=("beats", None))

            def action_open_write(self) -> None:
                self.exit(result=("write", None))

            def action_open_metronome(self) -> None:
                bpm = get("default_bpm")
                self.exit(result=("metronome", bpm))

            def action_show_adlibs(self) -> None:
                self.exit(result=("adlibs", None))

            def action_show_sessions(self) -> None:
                self.exit(result=("sessions", None))

        app = BeatDashApp()
        result = app.run()
        self._handle_result(result)

    def _handle_result(self, result) -> None:
        if result is None:
            return
        action, data = result
        if action == "beats":
            import subprocess, sys
            subprocess.run([sys.executable, "-m", "beater", "beat", "list"])
        elif action == "write":
            from beater.core.notepad import open_notepad
            open_notepad()
        elif action == "metronome":
            from beater.core.metronome import TerminalMetronome
            m = TerminalMetronome(bpm=data or 90)
            m.run_interactive()
        elif action == "adlibs":
            from beater.core.adlib_lib import render_table, all_adlibs
            from rich.console import Console
            Console().print(render_table(all_adlibs()))
        elif action == "sessions":
            from beater.core.session import list_sessions
            from rich.table import Table
            from rich.console import Console
            sessions = list_sessions()
            t = Table(title="Sessions", border_style="cyan")
            t.add_column("Name")
            t.add_column("BPM")
            t.add_column("Key")
            t.add_column("Modified")
            for s in sessions:
                t.add_row(s.get("name", ""), str(s.get("bpm", "")),
                          s.get("key", ""), s.get("modified", "")[:10])
            Console().print(t)

    def _run_rich_fallback(self) -> None:
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table

        console = Console()
        console.print(Panel(
            "[bold cyan]BEATER v1.0.0[/bold cyan]\n\n"
            "[yellow]textual not installed — install with:[/yellow]\n"
            "  pip install 'beater[all]'\n\n"
            "[bold]Available commands:[/bold]\n"
            "  beater metronome --bpm 140\n"
            "  beater beat list\n"
            "  beater beat play trap_01\n"
            "  beater write\n"
            "  beater adlib list\n"
            "  beater session list\n"
            "  beater --help",
            title="Welcome",
            border_style="cyan",
        ))
