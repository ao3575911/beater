"""User configuration, paths, and first-run asset generation."""

from __future__ import annotations

import json
import logging
from pathlib import Path

_CONFIG_DIR = Path.home() / ".config" / "beater"
_DATA_DIR = Path.home() / ".local" / "share" / "beater"
_PACKAGE_DATA = Path(__file__).parent.parent / "data"

DEFAULTS: dict = {
    "default_bpm": 90,
    "default_key": "Am",
    "default_time_sig": "4/4",
    "theme": "dark",
    "audio_device": None,
    "library_path": str(_DATA_DIR / "library"),
    "sessions_path": str(_DATA_DIR / "sessions"),
    "drafts_path": str(_DATA_DIR / "drafts"),
    "recordings_path": str(_DATA_DIR / "recordings"),
    "adlibs_path": str(_DATA_DIR / "adlibs"),
    "logs_path": str(_DATA_DIR / "logs"),
    "autosave_interval": 30,
    "count_in_bars": 1,
    "syllables_per_bar": 16,
}


def get_config_path() -> Path:
    return _CONFIG_DIR / "config.json"


def get_data_dir() -> Path:
    return _DATA_DIR


def get_package_data_dir() -> Path:
    return _PACKAGE_DATA


def load_config() -> dict:
    path = get_config_path()
    if not path.exists():
        return dict(DEFAULTS)
    try:
        with open(path) as f:
            data = json.load(f)
        return {**DEFAULTS, **data}
    except (json.JSONDecodeError, OSError):
        return dict(DEFAULTS)


def save_config(cfg: dict) -> None:
    path = get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)


def get(key: str):
    return load_config().get(key, DEFAULTS.get(key))


def set_value(key: str, value) -> None:
    cfg = load_config()
    cfg[key] = value
    save_config(cfg)


def reset() -> None:
    save_config(dict(DEFAULTS))


def ensure_dirs() -> None:
    cfg = load_config()
    for key in ("library_path", "sessions_path", "drafts_path",
                "recordings_path", "adlibs_path", "logs_path"):
        Path(cfg[key]).mkdir(parents=True, exist_ok=True)
    _CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def setup_logging() -> None:
    cfg = load_config()
    log_dir = Path(cfg["logs_path"])
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(log_dir / "beater.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def ensure_assets() -> None:
    """Generate synthesized audio assets on first run."""
    beats_dir = _PACKAGE_DATA / "beats"
    flag = _PACKAGE_DATA / ".assets_generated"
    if flag.exists():
        return
    try:
        from beater.generate_assets import generate_all
        generate_all()
        flag.touch()
    except Exception as exc:
        logging.warning("Asset generation failed: %s", exc)


def bootstrap() -> None:
    """Run on every `beater` invocation."""
    ensure_dirs()
    setup_logging()
    ensure_assets()
