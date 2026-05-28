# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install in editable mode (required for first-time setup)
pip install -e ".[dev]" --break-system-packages

# Run all tests
python -m pytest tests/ -v

# Run a single test file
python -m pytest tests/test_session.py -v

# Run a single test
python -m pytest tests/test_metronome.py::test_bpm_from_taps_basic

# Generate audio assets (runs automatically on first `beater` invocation)
python -m beater.generate_assets

# Run the CLI
beater --help
beater beat list
beater metronome --bpm 140
beater write --title "My Verse"
beater session save my_track --bpm 140 --key Cm
```

## Architecture

### Package layout

```
beater/
├── cli.py              # Click entry point — all commands and subgroups
├── app.py              # Textual interactive dashboard (launched by bare `beater`)
├── generate_assets.py  # Numpy-based WAV synthesis for demo beats + ad-libs
├── core/
│   ├── metronome.py    # BPM engine, tap tempo, Rich live terminal display
│   ├── beat_library.py # JSON catalog + pygame playback; reads data/beats/
│   ├── notepad.py      # Textual TextArea editor with syllable/rhyme stats
│   ├── adlib_lib.py    # Ad-lib catalog, playback, mic recording, live trigger
│   ├── tuner.py        # Pitch shift / auto-tune (delegates to audio/processor.py)
│   └── session.py      # JSON session save/load; active session in ~/.config/beater/
├── audio/
│   ├── engine.py       # pygame.mixer wrapper (play, stop, channel management)
│   ├── recorder.py     # sounddevice microphone recording
│   └── processor.py    # librosa-based pitch shift, auto-tune, BPM detection
├── io/
│   ├── importer.py     # Audio / session / lyrics import with Rich prompts
│   └── exporter.py     # Mixdown, stems, lyrics export; numpy WAV mixing
├── utils/
│   ├── config.py       # Paths (~/.config/beater/, ~/.local/share/beater/),
│   │                   # load/save JSON config, bootstrap() called on every invocation
│   ├── helpers.py      # Syllable counter, BPM-from-taps, key/scale utilities
│   └── rhyme.py        # Rhyme key extraction, line-pair detection, suggestions
└── data/
    ├── beats/{trap,boom_bap,drill,lofi}/  # Synthesized WAV loops + library.json
    ├── adlibs/                             # Synthesized vocal WAVs + library.json
    ├── click.wav / accent_click.wav       # Metronome sounds
    └── .assets_generated                  # Flag — skip regeneration after first run
```

### Data flow

- **Audio playback**: `core/*` → `audio/engine.py` (pygame.mixer) → system audio
- **Recording**: `core/adlib_lib.py` → `audio/recorder.py` (sounddevice) → WAV file
- **Pitch processing**: `core/tuner.py` → `audio/processor.py` (librosa) → WAV file
- **Session state**: JSON files in `~/.local/share/beater/sessions/`; active session pointer in `~/.config/beater/active_session.json`
- **Beat library**: built-in catalog from `data/beats/library.json` + user catalog from `~/.local/share/beater/library/beats.json`

### CLI structure

`cli.py` uses Click groups. Every command calls `_boot()` (= `config.bootstrap()`) as its first step, which ensures dirs exist, logging is set up, and assets are generated if missing.

### TUI components

- `app.py`: Textual dashboard with button nav; actions exit the App and the returned `result` tuple is handled by `BeaterDashboard._handle_result()`
- `core/notepad.py`: Textual `TextArea` editor; stats update via `on_text_area_changed`; auto-saves to `~/.local/share/beater/drafts/`

### Audio asset generation

`generate_assets.py` synthesizes everything from scratch using only numpy + stdlib `wave`. Key synth functions: `_kick`, `_snare`, `_hihat`, `_808`, and ad-lib vocals. Beat patterns are step-sequenced via `_make_beat()`. Run once on first invocation; `.assets_generated` flag prevents re-runs.

### Optional dependencies

- `librosa` — required for `beater tune` (pitch shift / auto-tune / BPM detection)
- `sounddevice` + `soundfile` — required for `beater adlib record`
- Core features (beat library, metronome, notepad, sessions) work without these
