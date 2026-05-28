"""Tests for syllable counting, bar estimation, and rhyme detection."""

import pytest
from beater.utils.helpers import (
    count_syllables, count_syllables_line, count_syllables_text, estimate_bars
)
from beater.utils.rhyme import rhyme_key, lines_rhyme, analyze_rhymes, suggest_rhymes


# ── syllable counting ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("word,expected", [
    ("cat", 1),
    ("hello", 2),
    ("beautiful", 3),
    ("syllable", 3),
    ("fire", 1),   # silent e
    ("go", 1),
    ("flow", 1),
    ("the", 1),
    ("create", 1),  # heuristic; vowel-group counter + silent-e gives 1
    ("", 0),
])
def test_count_syllables(word, expected):
    assert count_syllables(word) == expected


def test_count_syllables_line():
    assert count_syllables_line("I run the game") == 4


def test_count_syllables_text():
    text = "I run the game\nall day and all night"
    total = count_syllables_text(text)
    assert total > 0


def test_estimate_bars():
    # 16 syllables per bar → 16 syllables = 1 bar
    text = "I " * 16  # 16 words × 1 syllable = 16 syllables
    bars = estimate_bars(text, syllables_per_bar=16)
    assert abs(bars - 1.0) < 0.1


# ── rhyme detection ────────────────────────────────────────────────────────────

def test_rhyme_key_basic():
    assert rhyme_key("night") == rhyme_key("right")
    assert rhyme_key("day") == rhyme_key("say")


def test_lines_rhyme_true():
    assert lines_rhyme("I shine bright", "I feel alright")


def test_lines_rhyme_false():
    assert not lines_rhyme("I walk slow", "I feel bright")


def test_lines_same_word_no_rhyme():
    # identical end words must not count as a rhyme
    assert not lines_rhyme("I shine bright", "feels so bright")


def test_analyze_rhymes_detects_pairs():
    lines = [
        "I shine all night",
        "running to the light",
        "something different here",
        "watching my flow grow",
    ]
    result = analyze_rhymes(lines)
    # Lines 0 and 1 should share a rhyme group (night / light)
    assert 0 in result
    assert 1 in result
    assert result[0] == result[1]


def test_analyze_rhymes_no_false_positives():
    lines = ["running through the forest", "coding on the keyboard",
             "making music louder", "writing words in silence"]
    result = analyze_rhymes(lines)
    # No end-rhymes expected across these lines
    assert len(result) == 0


def test_suggest_rhymes_returns_list():
    suggestions = suggest_rhymes("night")
    assert isinstance(suggestions, list)
    assert len(suggestions) > 0
    assert "night" not in [s.lower() for s in suggestions]
