import json
import pytest
from pathlib import Path
from unittest.mock import patch

from src.config import (
    DEFAULT_CONFIG,
    ConfigValidationError,
    load_config,
    save_config,
)


def test_load_config_defaults_when_missing(tmp_path):
    with patch("src.config.config_path", return_value=tmp_path / "config.json"):
        with patch("src.config.config_dir", return_value=tmp_path):
            cfg = load_config()
    for key, val in DEFAULT_CONFIG.items():
        assert cfg[key] == val


def test_load_config_backfills_missing_keys(tmp_path):
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text(json.dumps({"work_duration_minutes": 30}))

    with patch("src.config.config_path", return_value=cfg_file):
        with patch("src.config.config_dir", return_value=tmp_path):
            cfg = load_config()

    assert cfg["work_duration_minutes"] == 30
    assert cfg["break_duration_minutes"] == DEFAULT_CONFIG["break_duration_minutes"]


def test_save_and_reload_roundtrip(tmp_path):
    cfg_file = tmp_path / "config.json"
    original = dict(DEFAULT_CONFIG)
    original["work_duration_minutes"] = 45

    with patch("src.config.config_path", return_value=cfg_file):
        with patch("src.config.config_dir", return_value=tmp_path):
            save_config(original)
            loaded = load_config()

    assert loaded["work_duration_minutes"] == 45


def test_invalid_work_duration_raises(tmp_path):
    cfg_file = tmp_path / "config.json"
    bad_cfg = dict(DEFAULT_CONFIG)
    bad_cfg["work_duration_minutes"] = 999

    with patch("src.config.config_path", return_value=cfg_file):
        with patch("src.config.config_dir", return_value=tmp_path):
            with pytest.raises(ConfigValidationError, match="work_duration_minutes"):
                save_config(bad_cfg)


def test_invalid_hotkey_raises(tmp_path):
    cfg_file = tmp_path / "config.json"
    bad_cfg = dict(DEFAULT_CONFIG)
    bad_cfg["emergency_hotkey"] = ""

    with patch("src.config.config_path", return_value=cfg_file):
        with patch("src.config.config_dir", return_value=tmp_path):
            with pytest.raises(ConfigValidationError, match="emergency_hotkey"):
                save_config(bad_cfg)


def test_corrupt_json_falls_back_to_defaults(tmp_path):
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text("{not valid json")

    with patch("src.config.config_path", return_value=cfg_file):
        with patch("src.config.config_dir", return_value=tmp_path):
            cfg = load_config()

    assert cfg["work_duration_minutes"] == DEFAULT_CONFIG["work_duration_minutes"]
