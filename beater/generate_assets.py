"""Synthesize demo beats, ad-libs, and metronome clicks using numpy."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

SR = 44100
DATA_DIR = Path(__file__).parent / "data"


# ── low-level synth ──────────────────────────────────────────────────────────

def _write_wav(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = np.clip(samples, -1.0, 1.0)
    data = (samples * 32767).astype(np.int16)
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(data.tobytes())


def _kick(duration: float = 0.5, freq_start: float = 180, freq_end: float = 45) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    freq = freq_start * np.exp(-t * 14) + freq_end
    phase = 2 * np.pi * np.cumsum(freq) / SR
    body = np.sin(phase)
    click = np.random.randn(n) * np.exp(-t * 120) * 0.25
    amp = np.exp(-t * 5) * (1 - np.exp(-t * 500))
    return (body + click) * amp


def _snare(duration: float = 0.22) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    noise = np.random.randn(n)
    for _ in range(3):
        noise = np.diff(noise, prepend=noise[0])
    tone = np.sin(2 * np.pi * 230 * t) * np.exp(-t * 35) * 0.3
    combined = noise * np.exp(-t * 14) * 0.7 + tone
    peak = np.max(np.abs(combined)) or 1
    return combined / peak * 0.72


def _hihat(duration: float = 0.04, open_hat: bool = False) -> np.ndarray:
    if open_hat:
        duration = 0.28
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    noise = np.random.randn(n)
    for _ in range(5):
        noise = np.diff(noise, prepend=noise[0])
    amp = np.exp(-t * (6 if open_hat else 55))
    result = noise * amp
    peak = np.max(np.abs(result)) or 1
    return result / peak * (0.38 if open_hat else 0.30)


def _808(duration: float = 1.1, pitch: float = 55) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    freq = pitch + pitch * 0.8 * np.exp(-t * 5)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    wave = np.sin(phase) * 0.8 + np.sin(2 * phase) * 0.25 + np.sin(3 * phase) * 0.08
    amp = np.exp(-t * 1.8)
    attack = np.minimum(t / 0.008, 1.0)
    return wave * amp * attack * 0.9


def _click(duration: float = 0.06, freq: float = 1000) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    wave = np.sin(2 * np.pi * freq * t)
    amp = np.exp(-t * 55)
    return wave * amp


def _accent_click(duration: float = 0.08, freq: float = 1500) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    wave = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    amp = np.exp(-t * 50)
    return wave / (np.max(np.abs(wave)) or 1) * 0.9


# ── beat composer ────────────────────────────────────────────────────────────

def _make_beat(bpm: float, pattern: dict[str, list[int]], sounds: dict[str, np.ndarray],
               bars: int = 2, steps_per_bar: int = 16) -> np.ndarray:
    total_steps = steps_per_bar * bars
    beat_dur = 60.0 / bpm
    step_dur = beat_dur / (steps_per_bar / 4)
    total_dur = step_dur * total_steps
    total_samples = int(total_dur * SR)
    output = np.zeros(total_samples)

    for snd_name, steps in pattern.items():
        snd = sounds.get(snd_name)
        if snd is None:
            continue
        for step in steps:
            start = int(step * step_dur * SR)
            if start >= total_samples:
                continue
            end = min(start + len(snd), total_samples)
            output[start:end] += snd[:end - start]

    peak = np.max(np.abs(output))
    if peak > 0.01:
        output = output / peak * 0.92
    return output


# ── ad-lib synths ────────────────────────────────────────────────────────────

def _yeah(duration: float = 0.4) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    # Falling pitch "yeah"
    freq = 300 * np.exp(-t * 3) + 180
    phase = 2 * np.pi * np.cumsum(freq) / SR
    wave = np.sin(phase) + 0.3 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
    noise = np.random.randn(n) * 0.05
    amp = np.exp(-t * 4) * (1 - np.exp(-t * 300))
    return (wave + noise) * amp * 0.8


def _uh(duration: float = 0.25) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    freq = 220 + 30 * np.exp(-t * 15)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    wave = np.sin(phase) + 0.4 * np.sin(2 * phase)
    noise = np.random.randn(n) * 0.04
    amp = np.exp(-t * 8) * (1 - np.exp(-t * 400))
    return (wave + noise) * amp * 0.75


def _skrrt(duration: float = 0.6) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    # Rising squeal
    freq = 400 * np.exp(t * 2.5)
    freq = np.clip(freq, 400, 3200)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    wave = np.sin(phase) + 0.15 * np.sin(3 * phase)
    amp = np.exp(-t * 2.5) * (1 - np.exp(-t * 200))
    return wave * amp * 0.7


def _lets_go(duration: float = 0.5) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    # Two-tone energetic burst
    freq1 = 260 + 80 * np.sin(2 * np.pi * 8 * t)
    freq2 = 390 + 60 * np.sin(2 * np.pi * 6 * t)
    p1 = 2 * np.pi * np.cumsum(freq1) / SR
    p2 = 2 * np.pi * np.cumsum(freq2) / SR
    wave = 0.6 * np.sin(p1) + 0.4 * np.sin(p2)
    noise = np.random.randn(n) * 0.06
    amp = np.exp(-t * 3.5) * (1 - np.exp(-t * 250))
    return (wave + noise) * amp * 0.85


def _bow(duration: float = 0.5) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n)
    # Deep bass "bow"
    freq = 90 * np.exp(-t * 4) + 55
    phase = 2 * np.pi * np.cumsum(freq) / SR
    wave = np.sin(phase) + 0.5 * np.sin(2 * phase) + 0.2 * np.sin(3 * phase)
    shine = np.random.randn(n)
    for _ in range(4):
        shine = np.diff(shine, prepend=shine[0])
    shine *= np.exp(-t * 80) * 0.15
    amp = np.exp(-t * 3) * (1 - np.exp(-t * 400))
    return (wave + shine) * amp * 0.9


# ── beat patterns ────────────────────────────────────────────────────────────

def _trap_beat() -> np.ndarray:
    kick = _kick(0.6, 170, 45)
    snare = _snare(0.22)
    hh = _hihat(0.04)
    ohh = _hihat(0.25, open_hat=True)
    bass = _808(1.0, 52)

    sounds = {"kick": kick, "snare": snare, "hh": hh, "ohh": ohh, "808": bass}
    # 2 bars, 16 steps each (32 total at 140 BPM)
    pattern = {
        "kick":  [0, 3, 8, 11, 14, 16, 19, 24, 27, 30],
        "snare": [4, 12, 20, 28],
        "hh":    [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30],
        "ohh":   [6, 22],
        "808":   [0, 8, 16, 24],
    }
    return _make_beat(140, pattern, sounds, bars=2)


def _boom_bap_beat() -> np.ndarray:
    kick = _kick(0.7, 140, 42)
    snare = _snare(0.3)
    hh = _hihat(0.05)
    ohh = _hihat(0.35, open_hat=True)

    sounds = {"kick": kick, "snare": snare, "hh": hh, "ohh": ohh}
    pattern = {
        "kick":  [0, 6, 10, 16, 22],
        "snare": [4, 12, 20, 28],
        "hh":    [0, 4, 8, 12, 16, 20, 24, 28],
        "ohh":   [10, 26],
    }
    return _make_beat(90, pattern, sounds, bars=2)


def _drill_beat() -> np.ndarray:
    kick = _kick(0.55, 160, 48)
    snare = _snare(0.18)
    hh = _hihat(0.035)

    sounds = {"kick": kick, "snare": snare, "hh": hh}
    pattern = {
        "kick":  [0, 4, 7, 12, 16, 20, 23, 28],
        "snare": [4, 12, 20, 28],
        "hh":    list(range(0, 32, 1)),  # 32nd notes
    }
    return _make_beat(145, pattern, sounds, bars=2)


def _lofi_beat() -> np.ndarray:
    kick = _kick(0.8, 130, 40)
    snare = _snare(0.35)
    hh = _hihat(0.06)
    # Vinyl crackle via low-level noise
    crackle_len = int(SR * (60.0 / 80) * 4 * 2)
    crackle = np.random.randn(crackle_len) * 0.03

    sounds = {"kick": kick, "snare": snare, "hh": hh}
    pattern = {
        "kick":  [0, 9, 16, 25],
        "snare": [6, 14, 22, 30],
        "hh":    [0, 4, 8, 12, 16, 20, 24, 28],
    }
    beat = _make_beat(80, pattern, sounds, bars=2)
    crackle = crackle[:len(beat)]
    return beat + crackle


# ── library metadata ─────────────────────────────────────────────────────────

BEATS_META = [
    {
        "id": "trap_01",
        "name": "Night Crawler",
        "path": "beats/trap/night_crawler.wav",
        "category": "trap",
        "tags": ["dark", "140bpm", "808", "hype"],
        "bpm": 140,
        "key": "Cm",
        "duration": 3.43,
        "favorite": False,
    },
    {
        "id": "boom_bap_01",
        "name": "Head Nod",
        "path": "beats/boom_bap/head_nod.wav",
        "category": "boom_bap",
        "tags": ["classic", "90bpm", "dusty"],
        "bpm": 90,
        "key": "Am",
        "duration": 5.33,
        "favorite": False,
    },
    {
        "id": "drill_01",
        "name": "Ice Cap",
        "path": "beats/drill/ice_cap.wav",
        "category": "drill",
        "tags": ["cold", "145bpm", "gritty"],
        "bpm": 145,
        "key": "Gm",
        "duration": 3.31,
        "favorite": False,
    },
    {
        "id": "lofi_01",
        "name": "Chill Vibes",
        "path": "beats/lofi/chill_vibes.wav",
        "category": "lofi",
        "tags": ["smooth", "80bpm", "vinyl"],
        "bpm": 80,
        "key": "Dm",
        "duration": 6.0,
        "favorite": False,
    },
]

ADLIBS_META = [
    {"id": "yeah",    "name": "Yeah",    "path": "adlibs/yeah.wav",    "tags": ["hype", "classic"], "duration": 0.4},
    {"id": "uh",      "name": "Uh",      "path": "adlibs/uh.wav",      "tags": ["flow", "filler"],  "duration": 0.25},
    {"id": "skrrt",   "name": "Skrrt",   "path": "adlibs/skrrt.wav",   "tags": ["trap", "hype"],    "duration": 0.6},
    {"id": "lets_go", "name": "Let's Go","path": "adlibs/lets_go.wav", "tags": ["hype", "energy"],  "duration": 0.5},
    {"id": "bow",     "name": "Bow",     "path": "adlibs/bow.wav",     "tags": ["drill", "bass"],   "duration": 0.5},
]


# ── main entry ────────────────────────────────────────────────────────────────

def generate_all() -> None:
    print("Generating audio assets…")

    # Beats
    beats = [
        ("beats/trap/night_crawler.wav", _trap_beat()),
        ("beats/boom_bap/head_nod.wav",  _boom_bap_beat()),
        ("beats/drill/ice_cap.wav",       _drill_beat()),
        ("beats/lofi/chill_vibes.wav",    _lofi_beat()),
    ]
    for rel, samples in beats:
        path = DATA_DIR / rel
        _write_wav(path, samples)
        print(f"  ✓ {rel}")

    # Ad-libs
    adlibs = [
        ("adlibs/yeah.wav",    _yeah()),
        ("adlibs/uh.wav",      _uh()),
        ("adlibs/skrrt.wav",   _skrrt()),
        ("adlibs/lets_go.wav", _lets_go()),
        ("adlibs/bow.wav",     _bow()),
    ]
    for rel, samples in adlibs:
        path = DATA_DIR / rel
        _write_wav(path, samples)
        print(f"  ✓ {rel}")

    # Metronome clicks
    _write_wav(DATA_DIR / "click.wav", _click())
    _write_wav(DATA_DIR / "accent_click.wav", _accent_click())
    print("  ✓ click.wav / accent_click.wav")

    # Library JSON
    with open(DATA_DIR / "beats" / "library.json", "w") as f:
        json.dump(BEATS_META, f, indent=2)
    with open(DATA_DIR / "adlibs" / "library.json", "w") as f:
        json.dump(ADLIBS_META, f, indent=2)
    print("  ✓ library indexes")
    print("Assets ready.")


if __name__ == "__main__":
    generate_all()
