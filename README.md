# Beater

Terminal-native hip hop / rap production toolkit. Launch in under 2 seconds, stay in flow.

```
$ beater
```

![Beat library — Rich table view with BPM, key, category, and tags](assets/screenshot.png)

![Lyric notepad — full-screen editor with live syllable counter, bar estimator, and rhyme detection](assets/notepad.png)

![Metronome — threaded click engine with beat-grid display](assets/metronome.png)

## Install

```bash
pip install -e .
```

For pitch shift / auto-tune support:

```bash
pip install -e ".[pitch]"   # adds librosa
```

For microphone recording:

```bash
pip install sounddevice soundfile
```

## Commands

```bash
beater                              # Interactive dashboard (Textual TUI)

# Metronome
beater metronome --bpm 140          # Start click track at 140 BPM
beater metronome --bpm 90 --time-sig 3/4 --count-in 2
beater metronome tap                # Tap Enter on the beat to detect BPM

# Beat library
beater beat list                    # Browse all beats
beater beat list --category trap    # Filter by category
beater beat play trap_01            # Preview a beat (loops until Enter)
beater beat search "dark 140"       # Search by name, tag, BPM, or range
beater beat add ~/loop.wav --category custom --bpm 130
beater beat info trap_01

# Lyric notepad (full-screen TUI)
beater write                        # New blank session
beater write --title "Verse 2" --template verse
beater write --session my_track     # Attach to a saved session
# Inside the editor: Ctrl+S save · Ctrl+R rhymes · Ctrl+Q quit & save

# Ad-libs
beater adlib list
beater adlib play skrrt
beater adlib record "my_tag" --duration 5
beater adlib tag skrrt trap
beater adlib live --beat trap_01    # Press 1–9 to trigger over a beat

# Pitch / auto-tune (requires librosa)
beater tune vocal.wav --shift +3
beater tune vocal.wav --key Cm --amount 0.8 --style hard   # T-Pain
beater tune vocal.wav --key Am --style natural --graph

# Sessions
beater session save midnight_flow --bpm 140 --key Cm --beat trap_01
beater session list
beater session load midnight_flow
beater session delete midnight_flow

# Import / export
beater import ~/Downloads/loop.wav
beater import ~/sessions/collab.json
beater export --session midnight_flow                       # JSON
beater export --session midnight_flow --lyrics --format md
beater export --session midnight_flow --audio              # WAV mixdown
beater export --session midnight_flow --stems              # Separate files

# Config
beater config list
beater config set default_bpm 130
beater config set default_key Am
beater config reset
```

## Features

### Beat Library
Four synthesized demo loops included out of the box — no samples required. Beater generates them on first launch using numpy:

| ID | Name | BPM | Key | Style |
|----|------|-----|-----|-------|
| `trap_01` | Night Crawler | 140 | Cm | Trap — 808, hi-hat rolls |
| `boom_bap_01` | Head Nod | 90 | Am | Boom bap — dusty kick/snare |
| `drill_01` | Ice Cap | 145 | Gm | Drill — tight 32nd-note hats |
| `lofi_01` | Chill Vibes | 80 | Dm | Lo-fi — soft drums + vinyl crackle |

Import your own: `beater beat add myloop.wav --category custom`

### Lyric Notepad
Full-screen editor with a live stats bar:

```
BPM: 140  │  Syllables: 18  │  Words: 18  │  Bars: 1.1  │  Lines: 2
```

- **Syllable counter** — updates on every keystroke
- **Bar estimator** — syllables ÷ configurable syllables-per-bar (default 16)
- **Rhyme detection** — `Ctrl+R` groups end-rhymes; normalizes vowel spelling so `streets` / `beats` / `heat` all share a rhyme group
- **Auto-save** — drafts written to `~/.local/share/beater/drafts/` every 30 s
- **Templates** — `--template verse`, `hook`, `full`, `freestyle`

### Metronome
Precise threaded click engine with Rich live display:

```
╭──────────────── BEATER METRONOME ────────────────╮
│   120 BPM  4/4  Bar 3                            │
│                                                  │
│    ○  ○  ●  ○                                    │
│                                                  │
│  Press Ctrl+C or q to stop                       │
╰──────────────────────────────────────────────────╯
```

### Ad-Libs
Five default synthesized vocalizations: `yeah`, `uh`, `skrrt`, `lets_go`, `bow`. Record your own with `beater adlib record`. Live trigger mode lets you fire them over a looping beat during a freestyle.

## Architecture

```
beater/
├── cli.py              # Click entry point
├── app.py              # Textual dashboard
├── generate_assets.py  # numpy WAV synthesis (runs once on first launch)
├── core/               # metronome, beat_library, notepad, adlib_lib, tuner, session
├── audio/              # engine (pygame), recorder (sounddevice), processor (librosa)
├── io/                 # importer, exporter
└── utils/              # config, helpers (syllable counter), rhyme engine
```

State is stored in standard XDG paths:

| Path | Contents |
|------|----------|
| `~/.config/beater/config.json` | User settings |
| `~/.local/share/beater/sessions/` | Saved sessions (JSON) |
| `~/.local/share/beater/drafts/` | Auto-saved lyrics |
| `~/.local/share/beater/recordings/` | Mic recordings |

## Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

45 tests covering metronome BPM math, beat library catalog, syllable counting, rhyme detection, and session roundtrips.

## License

MIT
