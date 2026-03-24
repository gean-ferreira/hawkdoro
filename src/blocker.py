import sys
import subprocess
from typing import Optional


class InputBlocker:
    """
    Platform-specific system-wide input blocking.

    Windows : ctypes BlockInput(True/False) — no elevation required.
    macOS   : CGEventTapCreate (requires Accessibility permission).
    Linux   : xinput --disable/--enable per device (X11 only).
    """

    def __init__(self):
        self._blocked = False
        self._linux_device_ids: list[str] = []

        if sys.platform == "linux":
            self._linux_device_ids = self._get_xinput_ids()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def block(self) -> None:
        if self._blocked:
            return
        try:
            if sys.platform == "win32":
                self._win_block(True)
            elif sys.platform == "darwin":
                self._mac_block(True)
            else:
                self._linux_block(True)
            self._blocked = True
        except Exception as exc:
            print(f"[hawkdoro] Warning: could not block input: {exc}")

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

    @property
    def is_blocked(self) -> bool:
        return self._blocked

    # ------------------------------------------------------------------
    # Windows
    # ------------------------------------------------------------------

    def _win_block(self, block: bool) -> None:
        import ctypes
        ctypes.windll.user32.BlockInput(bool(block))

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
            self._mac_tap = tap
            source = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
            Quartz.CFRunLoopAddSource(
                Quartz.CFRunLoopGetCurrent(),
                source,
                Quartz.kCFRunLoopCommonModes,
            )
            Quartz.CGEventTapEnable(tap, True)
        else:
            if hasattr(self, "_mac_tap"):
                Quartz.CGEventTapEnable(self._mac_tap, False)
                del self._mac_tap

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
