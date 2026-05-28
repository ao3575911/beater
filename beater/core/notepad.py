"""Full-screen lyric editor with syllable counting and rhyme highlighting."""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

VERSE_TEMPLATE = """[Verse]


[Hook]


[Bridge]

"""

TEMPLATES = {
    "verse": "[Verse]\n\n\n\n[Hook]\n\n\n",
    "hook": "[Hook]\n\n\n\n",
    "freestyle": "",
    "full": "[Intro]\n\n\n[Verse 1]\n\n\n\n[Hook]\n\n\n\n[Verse 2]\n\n\n\n[Hook]\n\n\n\n[Outro]\n\n",
}


class NotepadApp:
    """Textual-based lyric editor."""

    def __init__(self, title: str = "Untitled", initial_text: str = "",
                 bpm: int = 90, session_name: Optional[str] = None,
                 autosave_path: Optional[Path] = None,
                 autosave_interval: int = 30) -> None:
        self.title = title
        self.initial_text = initial_text
        self.bpm = bpm
        self.session_name = session_name
        self.autosave_path = autosave_path
        self.autosave_interval = autosave_interval
        self._final_text: Optional[str] = None
        self._last_saved: Optional[str] = None

    @property
    def final_text(self) -> Optional[str]:
        return self._final_text

    def run(self) -> Optional[str]:
        """Launch the TUI and return the final text."""
        try:
            from textual.app import App, ComposeResult
            from textual.widgets import Header, Footer, TextArea, Static
            from textual.binding import Binding
            from textual.reactive import reactive
        except ImportError:
            log.error("textual not installed")
            return self._fallback_editor()

        from beater.utils.helpers import count_syllables_text, estimate_bars
        from beater.utils.rhyme import analyze_rhymes

        notepad_self = self

        class NotepadTUI(App):
            CSS = """
            Screen {
                layout: vertical;
            }
            #stats-bar {
                height: 1;
                background: $panel;
                color: $text-muted;
                padding: 0 1;
            }
            #rhyme-panel {
                height: 3;
                background: $panel;
                border-top: solid $primary;
                padding: 0 1;
                overflow: hidden;
            }
            TextArea {
                height: 1fr;
            }
            """

            BINDINGS = [
                Binding("ctrl+s", "save", "Save"),
                Binding("ctrl+q", "quit_save", "Quit & Save"),
                Binding("escape", "quit_save", "Quit"),
                Binding("ctrl+r", "show_rhymes", "Rhymes"),
            ]

            def compose(self) -> ComposeResult:
                yield Header()
                yield Static("", id="stats-bar")
                area = TextArea(notepad_self.initial_text, id="editor",
                                language=None, show_line_numbers=True)
                yield area
                yield Static("", id="rhyme-panel")
                yield Footer()

            def on_mount(self) -> None:
                self.title = f"BEATER — {notepad_self.title}"
                self._update_stats("")
                if notepad_self.autosave_interval > 0 and notepad_self.autosave_path:
                    self.set_interval(notepad_self.autosave_interval, self._autosave)

            def on_text_area_changed(self, event: TextArea.Changed) -> None:
                self._update_stats(event.text_area.text)

            def _update_stats(self, text: str) -> None:
                from beater.utils.helpers import count_syllables_text, estimate_bars
                syllables = count_syllables_text(text)
                words = len(text.split())
                bars = estimate_bars(text)
                stats = (f"  BPM: {notepad_self.bpm}  │  "
                         f"Syllables: {syllables}  │  "
                         f"Words: {words}  │  "
                         f"Bars: {bars:.1f}  │  "
                         f"Lines: {len(text.splitlines())}")
                self.query_one("#stats-bar", Static).update(stats)

            def action_save(self) -> None:
                editor = self.query_one("#editor", TextArea)
                text = editor.text
                self._do_save(text)
                self.notify("Saved.", severity="information")

            def _do_save(self, text: str) -> None:
                notepad_self._final_text = text
                if notepad_self.autosave_path:
                    try:
                        notepad_self.autosave_path.parent.mkdir(parents=True, exist_ok=True)
                        notepad_self.autosave_path.write_text(text)
                        notepad_self._last_saved = datetime.now().strftime("%H:%M:%S")
                    except Exception as exc:
                        log.error("Save failed: %s", exc)

            def _autosave(self) -> None:
                editor = self.query_one("#editor", TextArea)
                self._do_save(editor.text)

            def action_quit_save(self) -> None:
                editor = self.query_one("#editor", TextArea)
                self._do_save(editor.text)
                self.exit()

            def action_show_rhymes(self) -> None:
                editor = self.query_one("#editor", TextArea)
                text = editor.text
                lines = text.splitlines()
                from beater.utils.rhyme import analyze_rhymes, suggest_rhymes
                rhyme_map = analyze_rhymes(lines)
                panel = self.query_one("#rhyme-panel", Static)
                if not rhyme_map:
                    panel.update("  [dim]No rhymes detected yet.[/dim]")
                    return
                groups: dict[str, list[str]] = {}
                for idx, color in rhyme_map.items():
                    if idx < len(lines):
                        last_words = lines[idx].split()
                        lw = last_words[-1] if last_words else ""
                        groups.setdefault(color, []).append(lw)
                parts = []
                for color, words in list(groups.items())[:4]:
                    parts.append(f"[{color}]" + " / ".join(words[:4]) + f"[/{color}]")
                panel.update("  Rhymes: " + "  ·  ".join(parts))

        app = NotepadTUI()
        app.run()
        return self._final_text

    def _fallback_editor(self) -> str:
        """Simple line-by-line editor when textual isn't available."""
        print(f"\n=== BEATER NOTEPAD: {self.title} ===")
        print("(textual not installed — using basic editor)")
        print("Type lyrics. Enter blank line twice to finish.\n")
        lines = self.initial_text.splitlines() if self.initial_text else []
        blank_count = 0
        try:
            while True:
                line = input("> ")
                if line == "":
                    blank_count += 1
                    if blank_count >= 2:
                        break
                    lines.append("")
                else:
                    blank_count = 0
                    lines.append(line)
        except (EOFError, KeyboardInterrupt):
            pass
        text = "\n".join(lines)
        self._final_text = text
        return text


def open_notepad(title: str = "Untitled", template: Optional[str] = None,
                 bpm: int = 90, existing_text: str = "",
                 session_name: Optional[str] = None) -> Optional[str]:
    """Open the notepad TUI and return the final text."""
    from beater.utils.config import get
    drafts = Path(get("drafts_path"))
    safe_title = "".join(c if c.isalnum() or c in "-_ " else "_" for c in title)
    autosave_path = drafts / f"{safe_title}.txt"

    initial = existing_text
    if not initial and template:
        initial = TEMPLATES.get(template, "")

    app = NotepadApp(
        title=title,
        initial_text=initial,
        bpm=bpm,
        session_name=session_name,
        autosave_path=autosave_path,
    )
    return app.run()
