import csv
import json
import sys
from datetime import datetime, date
from pathlib import Path

from src.config import config_dir


def _sessions_path() -> Path:
    return config_dir() / "sessions.jsonl"


def record_session(
    work_minutes: float,
    break_minutes: float,
    completed: bool,
    emergency_used: bool,
) -> None:
    path = _sessions_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "date": datetime.now().isoformat(),
        "work_minutes": round(work_minutes, 2),
        "break_minutes": round(break_minutes, 2),
        "completed": completed,
        "emergency_used": emergency_used,
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def _read_sessions() -> list[dict]:
    path = _sessions_path()
    if not path.exists():
        return []
    sessions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    sessions.append(json.loads(line))
                except json.JSONDecodeError:
                    print("[Hawkdoro] Aviso: entrada de sessão malformada ignorada", file=sys.stderr)
                    continue
    return sessions


def get_summary() -> dict:
    sessions = _read_sessions()
    today_str = date.today().isoformat()

    total_work = 0.0
    total_sessions = 0
    today_work = 0.0
    today_sessions = 0
    emergency_count = 0

    for s in sessions:
        total_work += s.get("work_minutes", 0)
        total_sessions += 1
        if s.get("emergency_used"):
            emergency_count += 1
        session_date = s.get("date", "")[:10]
        if session_date == today_str:
            today_work += s.get("work_minutes", 0)
            today_sessions += 1

    return {
        "total_sessions": total_sessions,
        "total_work_minutes": round(total_work, 2),
        "today_sessions": today_sessions,
        "today_work_minutes": round(today_work, 2),
        "emergency_count": emergency_count,
    }


def export_csv(output_path: str) -> None:
    sessions = _read_sessions()
    fieldnames = ["date", "work_minutes", "break_minutes", "completed", "emergency_used"]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sessions)
