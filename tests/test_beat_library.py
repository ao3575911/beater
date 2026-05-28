"""Tests for beat library catalog operations."""

import json
import pytest
from pathlib import Path


def test_all_beats_returns_list():
    from beater.core.beat_library import all_beats
    beats = all_beats()
    assert isinstance(beats, list)


def test_builtin_beats_have_required_fields():
    from beater.core.beat_library import all_beats
    for b in all_beats():
        assert "id" in b
        assert "name" in b
        assert "category" in b
        assert "bpm" in b


def test_find_by_id(tmp_path, monkeypatch):
    from beater.core import beat_library as bl

    sample_beats = [{"id": "test_01", "name": "Test Beat", "path": "beats/trap/t.wav",
                     "category": "trap", "tags": [], "bpm": 130, "key": "Am",
                     "duration": 3.0, "favorite": False}]
    lib_file = tmp_path / "beats.json"
    lib_file.write_text(json.dumps(sample_beats))

    monkeypatch.setattr(bl, "_user_library_path", lambda: lib_file)
    monkeypatch.setattr(bl, "_load_builtin", lambda: [])

    result = bl.find("test_01")
    assert result is not None
    assert result["name"] == "Test Beat"


def test_find_case_insensitive(tmp_path, monkeypatch):
    from beater.core import beat_library as bl

    sample = [{"id": "x_01", "name": "Night Crawler", "path": "p.wav",
               "category": "trap", "tags": [], "bpm": 140, "key": "Cm",
               "duration": 3.0, "favorite": False}]
    lib_file = tmp_path / "beats.json"
    lib_file.write_text(json.dumps(sample))
    monkeypatch.setattr(bl, "_user_library_path", lambda: lib_file)
    monkeypatch.setattr(bl, "_load_builtin", lambda: [])

    assert bl.find("night crawler") is not None


def test_search_by_tag(tmp_path, monkeypatch):
    from beater.core import beat_library as bl

    sample = [
        {"id": "a", "name": "Beat A", "path": "", "category": "trap",
         "tags": ["dark", "808"], "bpm": 140, "key": "Cm", "duration": 3.0, "favorite": False},
        {"id": "b", "name": "Beat B", "path": "", "category": "lofi",
         "tags": ["smooth"], "bpm": 80, "key": "Am", "duration": 6.0, "favorite": False},
    ]
    lib_file = tmp_path / "beats.json"
    lib_file.write_text(json.dumps(sample))
    monkeypatch.setattr(bl, "_user_library_path", lambda: lib_file)
    monkeypatch.setattr(bl, "_load_builtin", lambda: [])

    results = bl.search("dark")
    assert len(results) == 1
    assert results[0]["id"] == "a"


def test_search_by_bpm_range(tmp_path, monkeypatch):
    from beater.core import beat_library as bl

    sample = [
        {"id": "a", "bpm": 90, "name": "Slow", "path": "", "category": "boom_bap",
         "tags": [], "key": "Am", "duration": 5.0, "favorite": False},
        {"id": "b", "bpm": 140, "name": "Fast", "path": "", "category": "trap",
         "tags": [], "key": "Cm", "duration": 3.0, "favorite": False},
    ]
    lib_file = tmp_path / "beats.json"
    lib_file.write_text(json.dumps(sample))
    monkeypatch.setattr(bl, "_user_library_path", lambda: lib_file)
    monkeypatch.setattr(bl, "_load_builtin", lambda: [])

    results = bl.search("80-100")
    ids = [r["id"] for r in results]
    assert "a" in ids
    assert "b" not in ids
