"""Pygame-based audio playback engine."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

try:
    import pygame
    import pygame.mixer as _mixer
    _PYGAME = True
except ImportError:
    _PYGAME = False
    log.warning("pygame not available — audio playback disabled")

_lock = threading.Lock()
_initialized = False


def _ensure_init() -> bool:
    global _initialized
    if not _PYGAME:
        return False
    with _lock:
        if not _initialized:
            try:
                pygame.mixer.pre_init(44100, -16, 1, 512)
                pygame.mixer.init()
                _initialized = True
            except Exception as exc:
                log.warning("pygame.mixer init failed: %s", exc)
                return False
    return _initialized


def play(path: Path | str, loop: bool = False) -> Optional[object]:
    """Play a WAV file. Returns the channel or None."""
    if not _ensure_init():
        return None
    path = Path(path)
    if not path.exists():
        log.warning("Audio file not found: %s", path)
        return None
    try:
        sound = pygame.mixer.Sound(str(path))
        loops = -1 if loop else 0
        channel = sound.play(loops=loops)
        return channel
    except Exception as exc:
        log.error("Playback error: %s", exc)
        return None


def stop_all() -> None:
    if _ensure_init():
        try:
            pygame.mixer.stop()
        except Exception:
            pass


def stop_channel(channel) -> None:
    if channel is not None:
        try:
            channel.stop()
        except Exception:
            pass


def is_playing(channel) -> bool:
    if channel is None:
        return False
    try:
        return bool(channel.get_busy())
    except Exception:
        return False


def play_once_blocking(path: Path | str) -> None:
    """Play a sound and block until it finishes."""
    if not _ensure_init():
        return
    path = Path(path)
    if not path.exists():
        return
    try:
        sound = pygame.mixer.Sound(str(path))
        channel = sound.play()
        while channel and channel.get_busy():
            pygame.time.wait(10)
    except Exception as exc:
        log.error("Blocking playback error: %s", exc)


def set_volume(channel, vol: float) -> None:
    """Set channel volume 0.0–1.0."""
    if channel is not None:
        try:
            channel.set_volume(max(0.0, min(1.0, vol)))
        except Exception:
            pass
