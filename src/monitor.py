import threading
from typing import Callable, Optional

from pynput import keyboard, mouse


class InteractionMonitor:
    """
    Listens for any keyboard or mouse event and fires on_first_interaction
    exactly once per active listening session.

    Call start() to begin listening, stop() to tear down listeners.
    After stop(), a new call to start() resets the one-shot gate so the
    next interaction is detected again (for subsequent Pomodoro cycles).
    """

    def __init__(self, on_first_interaction: Callable):
        self._callback = on_first_interaction
        self._fired = threading.Event()
        self._kbd_listener: Optional[keyboard.Listener] = None
        self._mouse_listener: Optional[mouse.Listener] = None

    def start(self) -> None:
        self._fired.clear()
        self._kbd_listener = keyboard.Listener(on_press=self._handle_event)
        self._mouse_listener = mouse.Listener(
            on_move=self._handle_event,
            on_click=self._handle_event,
            on_scroll=self._handle_event,
        )
        self._kbd_listener.start()
        self._mouse_listener.start()

    def stop(self) -> None:
        if self._kbd_listener is not None:
            self._kbd_listener.stop()
            self._kbd_listener = None
        if self._mouse_listener is not None:
            self._mouse_listener.stop()
            self._mouse_listener = None

    def _handle_event(self, *args) -> None:
        # Fire the callback exactly once; gate with threading.Event
        if not self._fired.is_set():
            self._fired.set()
            self._callback()
