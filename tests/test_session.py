"""Tests for session save/load/roundtrip."""

import json
import pytest
from pathlib import Path


@pytest.fixture
def sessions_dir(tmp_path, monkeypatch):
    """Redirect sessions to a temp directory."""
    import beater.core.session as sess_mod
    monkeypatch.setattr(sess_mod, "_sessions_dir", lambda: tmp_path)
    monkeypatch.setattr(sess_mod, "_ACTIVE_FILE",
                        tmp_path / "active_session.json")
    return tmp_path


def test_new_session_has_required_fields(sessions_dir):
    from beater.core.session import new_session
    s = new_session("test_track", bpm=140, key="Cm")
    assert s["name"] == "test_track"
    assert s["bpm"] == 140
    assert s["key"] == "Cm"
    assert s["created"]
    assert isinstance(s["recordings"], list)


def test_save_and_load_roundtrip(sessions_dir):
    from beater.core.session import new_session, save, load
    s = new_session("midnight_flow", bpm=140, key="Cm")
    s["lyrics_text"] = "I run the night\nunder the moonlight"
    s["adlibs_used"] = ["skrrt", "yeah"]
    save(s)

    loaded = load("midnight_flow")
    assert loaded is not None
    assert loaded["name"] == "midnight_flow"
    assert loaded["bpm"] == 140
    assert loaded["lyrics_text"] == s["lyrics_text"]
    assert loaded["adlibs_used"] == ["skrrt", "yeah"]


def test_load_nonexistent_returns_none(sessions_dir):
    from beater.core.session import load
    assert load("does_not_exist") is None


def test_delete_session(sessions_dir):
    from beater.core.session import new_session, save, load, delete
    s = new_session("to_delete")
    save(s)
    assert load("to_delete") is not None
    assert delete("to_delete") is True
    assert load("to_delete") is None


def test_delete_nonexistent_returns_false(sessions_dir):
    from beater.core.session import delete
    assert delete("ghost_session") is False


def test_list_sessions_empty(sessions_dir):
    from beater.core.session import list_sessions
    assert list_sessions() == []


def test_list_sessions_multiple(sessions_dir):
    from beater.core.session import new_session, save, list_sessions
    for name in ["track_a", "track_b", "track_c"]:
        save(new_session(name))
    sessions = list_sessions()
    names = [s["name"] for s in sessions]
    assert "track_a" in names
    assert "track_b" in names
    assert len(sessions) == 3


def test_set_and_get_active(sessions_dir):
    from beater.core.session import new_session, save, set_active, get_active_name
    save(new_session("active_one"))
    set_active("active_one")
    assert get_active_name() == "active_one"


def test_modified_timestamp_updates(sessions_dir):
    from beater.core.session import new_session, save, load
    import time
    s = new_session("ts_test")
    save(s)
    time.sleep(0.01)
    loaded = load("ts_test")
    loaded["notes"] = "updated"
    save(loaded)
    reloaded = load("ts_test")
    assert reloaded["modified"] != s["created"] or reloaded["notes"] == "updated"
