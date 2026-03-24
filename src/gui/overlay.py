import sys
import tkinter as tk
from typing import Optional


class BreakOverlay:
    """
    Fullscreen blocking overlay shown during the break phase.
    Displays a countdown timer and an emergency-unblock hint.
    """

    BG = "#1a1a2e"
    FG_TITLE = "#e0e0e0"
    FG_COUNTDOWN = "#f5c518"
    FG_HINT = "#555577"

    def __init__(self, root: tk.Tk):
        self._root = root
        self._win: Optional[tk.Toplevel] = None
        self._after_id: Optional[str] = None
        self._remaining = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def show(self, duration_seconds: int, emergency_hotkey: str = "Ctrl+Shift+E") -> None:
        self._remaining = duration_seconds
        self._emergency_hotkey = emergency_hotkey
        self._build_window()
        self._tick()

    def hide(self) -> None:
        if self._after_id is not None:
            self._root.after_cancel(self._after_id)
            self._after_id = None
        if self._win is not None:
            try:
                self._win.grab_release()
                self._win.destroy()
            except tk.TclError:
                pass
            self._win = None

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _build_window(self) -> None:
        self._win = tk.Toplevel(self._root)
        win = self._win

        win.overrideredirect(True)
        win.configure(bg=self.BG)

        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        win.geometry(f"{sw}x{sh}+0+0")

        win.attributes("-topmost", True)
        if sys.platform == "win32":
            win.attributes("-fullscreen", True)
            self._win_force_topmost()

        # --- layout ---
        win.rowconfigure(0, weight=1)
        win.rowconfigure(1, weight=0)
        win.rowconfigure(2, weight=1)
        win.rowconfigure(3, weight=0)
        win.columnconfigure(0, weight=1)

        tk.Label(
            win,
            text="BREAK TIME",
            font=("Segoe UI", 48, "bold"),
            fg=self.FG_TITLE,
            bg=self.BG,
        ).grid(row=0, column=0, sticky="s", pady=(0, 10))

        self._countdown_var = tk.StringVar(value=self._fmt(self._remaining))
        tk.Label(
            win,
            textvariable=self._countdown_var,
            font=("Segoe UI", 72, "bold"),
            fg=self.FG_COUNTDOWN,
            bg=self.BG,
        ).grid(row=1, column=0)

        tk.Label(
            win,
            text="Step away and rest. Input is blocked.",
            font=("Segoe UI", 18),
            fg=self.FG_TITLE,
            bg=self.BG,
        ).grid(row=2, column=0, sticky="n", pady=(10, 0))

        tk.Label(
            win,
            text=f"Emergency unblock: {self._emergency_hotkey}",
            font=("Segoe UI", 12),
            fg=self.FG_HINT,
            bg=self.BG,
        ).grid(row=3, column=0, sticky="se", padx=20, pady=10)

        win.grab_set()

    def _win_force_topmost(self) -> None:
        """On Windows, push the window above the taskbar using SetWindowPos."""
        try:
            import ctypes
            self._root.after(50, self._do_win_topmost)
        except Exception:
            pass

    def _do_win_topmost(self) -> None:
        try:
            import ctypes
            if self._win is None:
                return
            hwnd = ctypes.windll.user32.FindWindowW(None, self._win.title() or "")
            if hwnd:
                ctypes.windll.user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0043)
        except Exception:
            pass

    def _tick(self) -> None:
        if self._win is None:
            return
        self._countdown_var.set(self._fmt(self._remaining))
        if self._remaining > 0:
            self._remaining -= 1
            self._after_id = self._root.after(1000, self._tick)

    @staticmethod
    def _fmt(seconds: int) -> str:
        m, s = divmod(max(0, seconds), 60)
        return f"{m:02d}:{s:02d}"
