from typing import Callable, Optional

from pynput import keyboard


class EmergencyHotkey:
    """
    Registers a global hotkey using pynput's GlobalHotKeys.

    The listener runs in its own daemon thread (pynput handles this).
    On Windows, pynput uses WH_KEYBOARD_LL which receives raw input before
    BlockInput() suppresses it, so this hotkey works even during input block.
    """

    def __init__(self, combo: str, callback: Callable):
        self._combo = combo
        self._callback = callback
        self._hotkeys: Optional[keyboard.GlobalHotKeys] = None

    def start(self) -> None:
        try:
            self._hotkeys = keyboard.GlobalHotKeys({self._combo: self._callback})
            self._hotkeys.start()
        except Exception:
            print(f"[Hawkdoro] Não foi possível registrar hotkey: {self._combo!r}")

    def stop(self) -> None:
        if self._hotkeys is not None:
            self._hotkeys.stop()
            self._hotkeys = None

    def update_combo(self, new_combo: str) -> None:
        self.stop()
        self._combo = new_combo
        self.start()
