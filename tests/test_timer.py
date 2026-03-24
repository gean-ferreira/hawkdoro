import threading
import pytest
from unittest.mock import MagicMock, patch

from src.timer import PomodoroTimer, TimerState


class FakeRoot:
    """Minimal fake tkinter root that executes after() callbacks immediately."""

    def after(self, ms, fn=None, *args):
        if fn is not None:
            fn(*args)


def make_timer(work_sec=2, break_sec=1, **callbacks):
    root = FakeRoot()
    return PomodoroTimer(root, work_sec, break_sec, **callbacks)


def test_initial_state():
    t = make_timer()
    assert t.state == TimerState.IDLE
    assert t.remaining == 0


def test_work_phase_fires_on_work_start():
    started = threading.Event()
    t = make_timer(work_sec=60, on_work_start=lambda: started.set())
    t.start_work_phase()
    assert started.is_set()
    t.stop()


def test_stop_returns_to_idle():
    t = make_timer(work_sec=60)
    t.start_work_phase()
    assert t.state == TimerState.WORKING
    t.stop()
    assert t.state == TimerState.IDLE


def test_work_completes_and_triggers_break(monkeypatch):
    work_ended = threading.Event()
    break_started = threading.Event()
    break_ended = threading.Event()

    t = make_timer(
        work_sec=1,
        break_sec=1,
        on_work_end=lambda: work_ended.set(),
        on_break_start=lambda: break_started.set(),
        on_break_end=lambda: break_ended.set(),
    )
    t.start_work_phase()

    assert work_ended.wait(timeout=5), "on_work_end never fired"
    assert break_started.wait(timeout=5), "on_break_start never fired"
    assert break_ended.wait(timeout=5), "on_break_end never fired"
    assert t.state == TimerState.IDLE


def test_skip_break_ends_break_immediately():
    break_ended = threading.Event()
    work_ended = threading.Event()

    t = make_timer(
        work_sec=1,
        break_sec=60,
        on_work_end=lambda: work_ended.set(),
        on_break_end=lambda: break_ended.set(),
    )
    t.start_work_phase()
    assert work_ended.wait(timeout=5)

    t.skip_break()
    assert break_ended.wait(timeout=2)
    assert t.state == TimerState.IDLE


def test_tick_callback_receives_remaining():
    ticks = []
    done = threading.Event()

    t = make_timer(
        work_sec=2,
        break_sec=1,
        on_tick=lambda r: ticks.append(r),
        on_break_end=lambda: done.set(),
    )
    t.start_work_phase()
    done.wait(timeout=10)

    assert len(ticks) > 0
    assert ticks[0] <= 2


def test_update_durations():
    t = make_timer(work_sec=25 * 60, break_sec=5 * 60)
    t.update_durations(30 * 60, 10 * 60)
    assert t.work_seconds == 30 * 60
    assert t.break_seconds == 10 * 60
