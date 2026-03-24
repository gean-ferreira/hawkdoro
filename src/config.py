import json
import os
import tempfile
from pathlib import Path

from platformdirs import user_config_dir

APP_NAME = "Hawkdoro"

DEFAULT_CONFIG = {
    "work_duration_minutes": 25,
    "break_duration_minutes": 5,
    "emergency_hotkey": "<ctrl>+<shift>+e",
    "show_overlay": True,
    "overlay_opacity": 0.95,
    "stats_enabled": True,
    "schema_version": 1,
}

def _valid_hotkey(v: object) -> bool:
    if not isinstance(v, str) or not v:
        return False
    try:
        from pynput import keyboard as kb
        kb.HotKey.parse(v)
        return True
    except Exception:
        return False


VALIDATORS = {
    "work_duration_minutes": lambda v: isinstance(v, int) and 1 <= v <= 480,
    "break_duration_minutes": lambda v: isinstance(v, int) and 1 <= v <= 120,
    "emergency_hotkey": _valid_hotkey,
    "show_overlay": lambda v: isinstance(v, bool),
    "overlay_opacity": lambda v: isinstance(v, (int, float)) and 0.5 <= v <= 1.0,
    "stats_enabled": lambda v: isinstance(v, bool),
    "schema_version": lambda v: isinstance(v, int) and v >= 1,
}


class ConfigValidationError(Exception):
    pass


def config_dir() -> Path:
    return Path(user_config_dir(APP_NAME))


def config_path() -> Path:
    return config_dir() / "config.json"


def load_config() -> dict:
    path = config_path()
    cfg = {}
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except (json.JSONDecodeError, OSError):
            cfg = {}

    # Back-fill missing keys from defaults
    changed = False
    for key, default in DEFAULT_CONFIG.items():
        if key not in cfg:
            cfg[key] = default
            changed = True

    # Validate all keys
    for key, validator in VALIDATORS.items():
        if key in cfg and not validator(cfg[key]):
            raise ConfigValidationError(
                f"Invalid value for '{key}': {cfg[key]!r}"
            )

    if changed:
        save_config(cfg)

    return cfg


def save_config(cfg: dict) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    # Validate before saving
    for key, validator in VALIDATORS.items():
        if key in cfg and not validator(cfg[key]):
            raise ConfigValidationError(
                f"Invalid value for '{key}': {cfg[key]!r}"
            )

    # Atomic write via temp file
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
