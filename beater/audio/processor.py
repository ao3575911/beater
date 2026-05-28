"""Audio processing: pitch shift, time stretch, effects."""

from __future__ import annotations

import logging
import wave
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

try:
    import numpy as np
    _NP = True
except ImportError:
    _NP = False

try:
    import librosa
    _LIBROSA = True
except ImportError:
    _LIBROSA = False


def _read_wav(path: Path):
    with wave.open(str(path), "r") as f:
        frames = f.readframes(f.getnframes())
        sr = f.getframerate()
        n_ch = f.getnchannels()
        sampwidth = f.getsampwidth()
    import numpy as np
    dtype = np.int16 if sampwidth == 2 else np.int32
    data = np.frombuffer(frames, dtype=dtype).astype(np.float32)
    if n_ch == 2:
        data = data[::2]  # take left channel
    return data / 32767.0, sr


def _write_wav(path: Path, samples, sr: int) -> None:
    import numpy as np
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = np.clip(samples, -1.0, 1.0)
    data = (samples * 32767).astype(np.int16)
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(data.tobytes())


def pitch_shift(input_path: Path, output_path: Path,
                semitones: float) -> Optional[Path]:
    """Shift pitch by `semitones`."""
    if not _LIBROSA or not _NP:
        log.error("librosa required for pitch shifting")
        return None
    try:
        y, sr = librosa.load(str(input_path), sr=None, mono=True)
        shifted = librosa.effects.pitch_shift(y, sr=sr, n_steps=semitones)
        _write_wav(output_path, shifted, sr)
        return output_path
    except Exception as exc:
        log.error("Pitch shift failed: %s", exc)
        return None


def autotune(input_path: Path, output_path: Path,
             key: str = "Am", amount: float = 0.8,
             style: str = "natural") -> Optional[Path]:
    """
    Quantize pitch to nearest note in key.
    style: 'hard' = full quantize, 'natural' = blended.
    """
    if not _LIBROSA or not _NP:
        log.error("librosa required for autotune")
        return None
    from beater.utils.helpers import key_to_root_and_mode, nearest_note_in_scale
    import numpy as np

    try:
        y, sr = librosa.load(str(input_path), sr=None, mono=True)
        root, mode = key_to_root_and_mode(key)

        # Frame-by-frame pitch detection + correction
        frame_length = 2048
        hop = 512
        pitches, magnitudes = librosa.piptrack(y=y, sr=sr,
                                               n_fft=frame_length,
                                               hop_length=hop)

        # Reconstruct with pitch correction (simplified)
        # For a true implementation we'd use phase vocoder per frame.
        # Here we compute an overall pitch ratio and apply it.
        # Find dominant pitch
        freqs = []
        for t in range(pitches.shape[1]):
            idx = magnitudes[:, t].argmax()
            f = pitches[idx, t]
            if f > 50:
                freqs.append(f)

        if not freqs:
            _write_wav(output_path, y, sr)
            return output_path

        median_f = float(np.median(freqs))
        target_f = nearest_note_in_scale(median_f, root, mode)
        if median_f > 0 and target_f > 0:
            ratio = target_f / median_f
            semitones = 12 * np.log2(ratio)
            blend = 1.0 if style == "hard" else amount
            shifted = librosa.effects.pitch_shift(y, sr=sr,
                                                  n_steps=semitones * blend)
        else:
            shifted = y

        _write_wav(output_path, shifted, sr)
        return output_path
    except Exception as exc:
        log.error("Autotune failed: %s", exc)
        return None


def detect_bpm(path: Path) -> Optional[float]:
    if not _LIBROSA:
        return None
    try:
        y, sr = librosa.load(str(path), sr=None, mono=True, duration=30)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        return float(round(float(tempo), 1))
    except Exception as exc:
        log.warning("BPM detection failed: %s", exc)
        return None


def get_pitch_contour(path: Path, hop: int = 512) -> list[tuple[float, float]]:
    """Return list of (time_sec, freq_hz) pairs."""
    if not _LIBROSA:
        return []
    try:
        y, sr = librosa.load(str(path), sr=None, mono=True)
        pitches, mags = librosa.piptrack(y=y, sr=sr, hop_length=hop)
        result = []
        for t in range(pitches.shape[1]):
            idx = mags[:, t].argmax()
            f = pitches[idx, t]
            if f > 50:
                result.append((t * hop / sr, float(f)))
        return result
    except Exception:
        return []
