"""Tests for metronome BPM calculation."""

import time
import pytest
from beater.utils.helpers import bpm_from_taps, parse_time_sig


def test_bpm_from_taps_basic():
    # 120 BPM = 0.5s intervals
    taps = [0.0, 0.5, 1.0, 1.5, 2.0]
    bpm = bpm_from_taps(taps)
    assert bpm is not None
    assert abs(bpm - 120.0) < 1.0


def test_bpm_from_taps_140():
    interval = 60.0 / 140
    taps = [i * interval for i in range(5)]
    bpm = bpm_from_taps(taps)
    assert bpm is not None
    assert abs(bpm - 140.0) < 1.0


def test_bpm_from_single_tap_returns_none():
    assert bpm_from_taps([0.0]) is None


def test_bpm_from_empty_returns_none():
    assert bpm_from_taps([]) is None


def test_parse_time_sig_44():
    assert parse_time_sig("4/4") == (4, 4)


def test_parse_time_sig_34():
    assert parse_time_sig("3/4") == (3, 4)


def test_parse_time_sig_68():
    assert parse_time_sig("6/8") == (6, 8)


def test_parse_time_sig_invalid():
    assert parse_time_sig("bad") == (4, 4)


def test_metronome_beat_interval():
    from beater.core.metronome import Metronome
    m = Metronome(bpm=120)
    assert abs(m.beat_interval - 0.5) < 1e-9


def test_metronome_bpm_clamp():
    from beater.core.metronome import Metronome
    m_lo = Metronome(bpm=10)
    m_hi = Metronome(bpm=999)
    assert m_lo.bpm == 40.0
    assert m_hi.bpm == 240.0
