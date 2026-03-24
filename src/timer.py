import threading
from enum import Enum, auto
from typing import Callable, Optional


class TimerState(Enum):
    IDLE = auto()
    WORKING = auto()
    BREAK = auto()


class PomodoroTimer:
    """
    Runs a Pomodoro work/break cycle on a daemon thread.

    All callbacks are dispatched onto the tkinter GUI thread via root.after(0, fn).
    The timer is activated externally by calling start_work_phase() once the
    first user interaction is detected.
    """

    def __init__(
        self,
        root,
        work_seconds: int,
        break_seconds: int,
        on_work_start: Optional[Callable] = None,
        on_work_end: Optional[Callable] = None,
        on_break_start: Optional[Callable] = None,
        on_break_end: Optional[Callable] = None,
        on_tick: Optional[Callable[[int], None]] = None,
    ):
        self._root = root
        self.work_seconds = work_seconds
        self.break_seconds = break_seconds

        self._on_work_start = on_work_start
        self._on_work_end = on_work_end
        self._on_break_start = on_break_start
        self._on_break_end = on_break_end
        self._on_tick = on_tick

        self._state = TimerState.IDLE
        self._remaining = 0
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    @property
    def state(self) -> TimerState:
        return self._state

    @property
    def remaining(self) -> int:
        return self._remaining

    def start_work_phase(self) -> None:
        if self._state != TimerState.IDLE:
            return
        self._state = TimerState.WORKING
        self._remaining = self.work_seconds
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_phase,
            args=(self.work_seconds, self._finish_work),
            daemon=True,
        )
        self._dispatch(self._on_work_start)
        self._thread.start()

    def _finish_work(self) -> None:
        self._state = TimerState.BREAK
        self._dispatch(self._on_work_end)
        self._remaining = self.break_seconds
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_phase,
            args=(self.break_seconds, self._finish_break),
            daemon=True,
        )
        self._dispatch(self._on_break_start)
        self._thread.start()

    def _finish_break(self) -> None:
        self._state = TimerState.IDLE
        self._dispatch(self._on_break_end)

    def _run_phase(self, total_seconds: int, on_done: Callable) -> None:
        remaining = total_seconds
        while remaining > 0:
            stopped = self._stop_event.wait(timeout=1.0)
            if stopped:
                return  # Timer was cancelled/stopped
            remaining -= 1
            self._remaining = remaining
            if self._on_tick:
                r = remaining
                self._root.after(0, lambda r=r: self._on_tick(r))
        # Phase completed naturally
        self._root.after(0, on_done)

    def skip_break(self) -> None:
        """Immediately end the break phase (emergency unblock)."""
        if self._state == TimerState.BREAK:
            self._stop_event.set()
            self._state = TimerState.IDLE
            self._dispatch(self._on_break_end)

    def stop(self) -> None:
        """Cancel any running phase and return to IDLE."""
        self._stop_event.set()
        self._state = TimerState.IDLE
        self._remaining = 0

    def reset(self) -> None:
        """Stop and reset to IDLE, ready for next cycle."""
        self.stop()

    def update_durations(self, work_seconds: int, break_seconds: int) -> None:
        self.work_seconds = work_seconds
        self.break_seconds = break_seconds

    def _dispatch(self, fn: Optional[Callable]) -> None:
        if fn is not None:
            self._root.after(0, fn)
