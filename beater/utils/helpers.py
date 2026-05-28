"""Common utilities."""

from __future__ import annotations

import re
import time
from typing import List


def count_syllables(word: str) -> int:
    """Heuristic syllable counter."""
    word = word.lower().strip(" .,;:!?\"'()-")
    if not word:
        return 0
    # Handle common contractions
    word = re.sub(r"n't", "", word)
    word = re.sub(r"'(ve|re|ll|d|s)\b", "", word)
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for ch in word:
        is_v = ch in vowels
        if is_v and not prev_vowel:
            count += 1
        prev_vowel = is_v
    # Silent e
    if word.endswith("e") and not word.endswith("le") and count > 1:
        count -= 1
    # Handle -ed ending
    if word.endswith("ed") and count > 1:
        count -= 1
    return max(1, count)


def count_syllables_line(line: str) -> int:
    return sum(count_syllables(w) for w in line.split())


def count_syllables_text(text: str) -> int:
    return sum(count_syllables_line(ln) for ln in text.splitlines())


def estimate_bars(text: str, syllables_per_bar: int = 16) -> float:
    total = count_syllables_text(text)
    return total / syllables_per_bar if syllables_per_bar else 0


def bpm_from_taps(tap_times: List[float]) -> float | None:
    if len(tap_times) < 2:
        return None
    intervals = [tap_times[i + 1] - tap_times[i] for i in range(len(tap_times) - 1)]
    avg = sum(intervals) / len(intervals)
    if avg <= 0:
        return None
    return round(60.0 / avg, 1)


def format_duration(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def parse_time_sig(sig: str) -> tuple[int, int]:
    parts = sig.split("/")
    if len(parts) == 2:
        try:
            return int(parts[0]), int(parts[1])
        except ValueError:
            pass
    return 4, 4


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


KEYS = ["C", "Cm", "C#", "C#m", "D", "Dm", "Eb", "Ebm",
        "E", "Em", "F", "Fm", "F#", "F#m", "G", "Gm",
        "Ab", "Abm", "A", "Am", "Bb", "Bbm", "B", "Bm"]

SCALE_SEMITONES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
}

NOTE_MAP = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
            "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
            "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def key_to_root_and_mode(key: str) -> tuple[int, str]:
    """Parse key string like 'Am', 'C#', 'Eb' into (root_semitone, mode)."""
    key = key.strip()
    if key.endswith("m"):
        root_str = key[:-1]
        mode = "minor"
    else:
        root_str = key
        mode = "major"
    root = NOTE_MAP.get(root_str, 0)
    return root, mode


def nearest_note_in_scale(pitch_hz: float, root: int, mode: str) -> float:
    """Quantize a pitch in Hz to the nearest note in the given scale."""
    import math
    if pitch_hz <= 0:
        return pitch_hz
    semitones = SCALE_SEMITONES[mode]
    # Convert to midi-like note number
    midi = 12 * math.log2(pitch_hz / 440.0) + 69
    midi_mod = midi % 12
    # Find nearest scale degree
    distances = [(abs(midi_mod - (root + s) % 12), (root + s) % 12) for s in semitones]
    # Also check octave wrapping
    distances += [(abs(midi_mod - ((root + s) % 12 + 12)), (root + s) % 12) for s in semitones]
    distances += [(abs(midi_mod - ((root + s) % 12 - 12)), (root + s) % 12) for s in semitones]
    _, target_mod = min(distances, key=lambda x: x[0])
    diff = target_mod - midi_mod
    if diff > 6:
        diff -= 12
    elif diff < -6:
        diff += 12
    quantized_midi = midi + diff
    return 440.0 * (2 ** ((quantized_midi - 69) / 12))
