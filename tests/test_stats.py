import csv
import pytest
from unittest.mock import patch
from pathlib import Path

from src import stats


def _patch_sessions_path(tmp_path):
    return patch("src.stats._sessions_path", return_value=tmp_path / "sessions.jsonl")


def test_record_and_summary(tmp_path):
    with _patch_sessions_path(tmp_path):
        stats.record_session(25.0, 5.0, completed=True, emergency_used=False)
        stats.record_session(15.0, 5.0, completed=False, emergency_used=True)
        summary = stats.get_summary()

    assert summary["total_sessions"] == 2
    assert summary["total_work_minutes"] == 40.0
    assert summary["emergency_count"] == 1


def test_export_csv(tmp_path):
    with _patch_sessions_path(tmp_path):
        stats.record_session(25.0, 5.0, completed=True, emergency_used=False)
        stats.record_session(20.0, 5.0, completed=True, emergency_used=True)
        out = str(tmp_path / "export.csv")
        stats.export_csv(out)

    with open(out, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 2
    assert rows[0]["work_minutes"] == "25.0"
    assert rows[1]["emergency_used"] == "True"


def test_summary_empty(tmp_path):
    with _patch_sessions_path(tmp_path):
        summary = stats.get_summary()

    assert summary["total_sessions"] == 0
    assert summary["total_work_minutes"] == 0.0


def test_corrupt_line_is_skipped(tmp_path):
    path = tmp_path / "sessions.jsonl"
    path.write_text('{"work_minutes": 10, "break_minutes": 5, "completed": true, "emergency_used": false, "date": "2026-01-01T00:00:00"}\n{bad json}\n')
    with _patch_sessions_path(tmp_path):
        summary = stats.get_summary()
    assert summary["total_sessions"] == 1
