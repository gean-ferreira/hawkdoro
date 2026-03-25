import sys
import subprocess
from typing import Any, Callable, Optional


class InputBlocker:
    """
    Platform-specific system-wide input blocking.

    Windows : pynput Listener(suppress=True) — no elevation required.
              Emergency hotkey is detected via kb.HotKey + listener.canonical()
              so left/right modifier variants are normalized correctly.
    macOS   : CGEventTapCreate (requires Accessibility permission).
    Linux   : xinput --disable/--enable per device (X11 only).
    """

    def __init__(self):
        self._blocked = False
        self._emergency_callback: Optional[Callable] = None
        self._emergency_hotkey_raw: Optional[str] = None
        self._kbd_listener = None
        self._mouse_listener = None
        self._mac_tap: Optional[Any] = None
        self._linux_device_ids: list[str] = []

        if sys.platform == "linux":
            self._linux_device_ids = self._get_xinput_ids()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def block(
        self,
        emergency_hotkey: Optional[str] = None,
        emergency_callback: Optional[Callable] = None,
    ) -> None:
        if self._blocked:
            return
        self._emergency_callback = emergency_callback
        self._emergency_hotkey_raw = emergency_hotkey
        try:
            if sys.platform == "win32":
                self._win_block(True)
            elif sys.platform == "darwin":
                self._mac_block(True)
            else:
                self._linux_block(True)
            self._blocked = True
        except Exception as exc:
            print(f"[Hawkdoro] Aviso: não foi possível bloquear o input: {exc}")

    def unblock(self) -> None:
        if not self._blocked:
            return
        try:
            if sys.platform == "win32":
                self._win_block(False)
            elif sys.platform == "darwin":
                self._mac_block(False)
            else:
                self._linux_block(False)
        finally:
            self._blocked = False
            self._emergency_callback = None
            self._emergency_hotkey_raw = None

    @property
    def is_blocked(self) -> bool:
        return self._blocked

    # ------------------------------------------------------------------
    # Windows — pynput suppress
    # ------------------------------------------------------------------

    def _win_block(self, block: bool) -> None:
        from pynput import keyboard as kb, mouse as ms

        if block:
            # Build a HotKey instance for the emergency combo.
            # kb.HotKey + listener.canonical() normalises ctrl_l/ctrl_r → ctrl, etc.
            hotkey_inst = None
            if self._emergency_callback and self._emergency_hotkey_raw:
                try:
                    hotkey_inst = kb.HotKey(
                        kb.HotKey.parse(self._emergency_hotkey_raw),
                        self._emergency_callback,
                    )
                except ValueError:
                    print(f"[Hawkdoro] Hotkey de emergência inválida {self._emergency_hotkey_raw!r}, bloqueando sem suporte a hotkey")

            # Use a list so the closures below can reference the listener after creation.
            _listener_ref: list = [None]

            def on_press(key):
                if hotkey_inst and _listener_ref[0]:
                    hotkey_inst.press(_listener_ref[0].canonical(key))

            def on_release(key):
                if hotkey_inst and _listener_ref[0]:
                    hotkey_inst.release(_listener_ref[0].canonical(key))

            self._kbd_listener = kb.Listener(
                on_press=on_press,
                on_release=on_release,
                suppress=True,
            )
            _listener_ref[0] = self._kbd_listener

            self._mouse_listener = ms.Listener(suppress=True)
            self._kbd_listener.start()
            self._mouse_listener.start()
        else:
            if self._kbd_listener is not None:
                self._kbd_listener.stop()
                self._kbd_listener = None
            if self._mouse_listener is not None:
                self._mouse_listener.stop()
                self._mouse_listener = None

    # ------------------------------------------------------------------
    # macOS
    # ------------------------------------------------------------------

    def _mac_block(self, block: bool) -> None:
        try:
            import Quartz
        except ImportError:
            raise RuntimeError(
                "PyObjC / Quartz is required for input blocking on macOS. "
                "Install it with: pip install pyobjc-framework-Quartz"
            )

        if block:
            tap = Quartz.CGEventTapCreate(
                Quartz.kCGSessionEventTap,
                Quartz.kCGHeadInsertEventTap,
                Quartz.kCGEventTapOptionDefault,
                Quartz.kCGEventMaskForAllEvents,
                lambda proxy, type_, event, refcon: None,
                None,
            )
            if tap is None:
                raise RuntimeError(
                    "Could not create CGEventTap. "
                    "Grant Accessibility permission in System Preferences."
                )
            self._mac_tap: Any = tap
            source = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
            Quartz.CFRunLoopAddSource(
                Quartz.CFRunLoopGetCurrent(),
                source,
                Quartz.kCFRunLoopCommonModes,
            )
            Quartz.CGEventTapEnable(tap, True)
        else:
            if self._mac_tap is not None:
                Quartz.CGEventTapEnable(self._mac_tap, False)
                self._mac_tap = None

    # ------------------------------------------------------------------
    # Linux (X11 only)
    # ------------------------------------------------------------------

    def _get_xinput_ids(self) -> list[str]:
        try:
            result = subprocess.run(
                ["xinput", "list", "--id-only"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return [line.strip() for line in result.stdout.splitlines() if line.strip()]
        except Exception:
            return []

    def _linux_block(self, block: bool) -> None:
        action = "--disable" if block else "--enable"
        for device_id in self._linux_device_ids:
            try:
                subprocess.run(
                    ["xinput", action, device_id],
                    capture_output=True,
                    timeout=5,
                )
            except Exception:
                pass
