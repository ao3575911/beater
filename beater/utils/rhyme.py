"""Rhyme detection and suggestion engine."""

from __future__ import annotations

import re
from typing import Dict, List, Optional


def _ending(word: str, n: int = 3) -> str:
    """Return the last n characters of a cleaned word."""
    w = re.sub(r"[^a-z]", "", word.lower())
    return w[-n:] if len(w) >= n else w


def _vowel_nucleus(word: str) -> str:
    """Extract the last vowel cluster + trailing consonants."""
    w = re.sub(r"[^a-z]", "", word.lower())
    vowels = "aeiouy"
    last_vowel_idx = -1
    for i in range(len(w) - 1, -1, -1):
        if w[i] in vowels:
            last_vowel_idx = i
            break
    if last_vowel_idx == -1:
        return w
    # Walk back to include the whole vowel cluster (e.g. "ee" in "streets")
    start = last_vowel_idx
    while start > 0 and w[start - 1] in vowels:
        start -= 1
    return w[start:]


# Map common vowel digraphs to a canonical phoneme symbol so that
# "beats" (ea→E) and "streets" (ee→E) share the same rhyme key.
_VOWEL_NORM = [
    ("igh", "I"), ("ight", "It"),
    ("ee", "E"), ("ea", "E"), ("ie", "E"), ("ei", "E"),
    ("oo", "U"), ("ou", "U"), ("ue", "U"), ("ew", "U"),
    ("ay", "A"), ("ai", "A"),
    ("ow", "O"), ("oa", "O"), ("oe", "O"),
    ("au", "AW"), ("aw", "AW"),
    ("oi", "OI"), ("oy", "OI"),
]


def _normalize_vowels(s: str) -> str:
    for src, dst in _VOWEL_NORM:
        s = s.replace(src, dst)
    return s


def rhyme_key(word: str) -> str:
    """Canonical rhyme key for a word, with vowel-spelling normalization."""
    nucleus = _vowel_nucleus(word)
    raw = nucleus if len(nucleus) >= 2 else _ending(word, 2)
    return _normalize_vowels(raw)


def lines_rhyme(line_a: str, line_b: str, strict: bool = False) -> bool:
    """Check if two lines end-rhyme."""
    last_a = _last_word(line_a)
    last_b = _last_word(line_b)
    if not last_a or not last_b or last_a == last_b:
        return False
    key_a = rhyme_key(last_a)
    key_b = rhyme_key(last_b)
    if strict:
        return key_a == key_b
    # Fuzzy: at least 2 chars overlap at end
    return len(key_a) >= 2 and len(key_b) >= 2 and (
        key_a[-2:] == key_b[-2:] or key_a == key_b
    )


def _last_word(line: str) -> str:
    words = re.findall(r"[a-zA-Z']+", line)
    return words[-1].lower() if words else ""


def analyze_rhymes(lines: List[str]) -> Dict[int, str]:
    """
    Assign a rhyme-group color label to each line index.
    Returns {line_idx: group_label} for lines that rhyme with at least one other.
    """
    keys: Dict[str, List[int]] = {}
    for i, line in enumerate(lines):
        lw = _last_word(line)
        if not lw:
            continue
        k = rhyme_key(lw)
        keys.setdefault(k, []).append(i)

    colors = ["red", "green", "yellow", "cyan", "magenta", "blue",
              "bright_red", "bright_green", "bright_cyan"]
    result: Dict[int, str] = {}
    color_idx = 0
    for group in keys.values():
        if len(group) >= 2:
            color = colors[color_idx % len(colors)]
            for idx in group:
                result[idx] = color
            color_idx += 1
    return result


SIMPLE_RHYME_DICT: Dict[str, List[str]] = {
    "ight": ["night", "right", "tight", "bright", "fight", "light", "might", "sight", "white"],
    "ay": ["day", "way", "say", "play", "stay", "pay", "ray", "lay", "sway", "spray"],
    "ow": ["flow", "glow", "know", "show", "grow", "blow", "slow", "throw"],
    "ame": ["flame", "game", "name", "fame", "came", "same", "claim", "aim"],
    "ine": ["shine", "line", "mine", "fine", "time", "crime", "rhyme", "prime"],
    "eat": ["heat", "beat", "street", "feet", "meet", "sweet", "deep", "keep"],
    "old": ["cold", "gold", "bold", "told", "fold", "hold", "soul", "roll", "control"],
    "ound": ["sound", "ground", "found", "round", "bound", "crown", "town", "down"],
    "ace": ["space", "place", "face", "race", "grace", "chase", "base", "case"],
    "ead": ["dead", "head", "red", "said", "bed", "bread", "spread", "thread"],
}


def suggest_rhymes(word: str, limit: int = 8) -> List[str]:
    """Return rhyme suggestions for a word."""
    key = rhyme_key(word.lower())  # normalized
    suggestions: List[str] = []
    for suffix, words in SIMPLE_RHYME_DICT.items():
        norm_suffix = _normalize_vowels(suffix)
        if key == norm_suffix or key.endswith(norm_suffix) or norm_suffix.endswith(key[-2:]):
            for w in words:
                if w.lower() != word.lower() and w not in suggestions:
                    suggestions.append(w)
        if len(suggestions) >= limit:
            break
    if not suggestions:
        end2 = key[-2:] if len(key) >= 2 else key
        for words in SIMPLE_RHYME_DICT.values():
            for w in words:
                nk = rhyme_key(w)
                if nk[-2:] == end2 and w.lower() != word.lower():
                    suggestions.append(w)
                if len(suggestions) >= limit:
                    break
    return suggestions[:limit]
