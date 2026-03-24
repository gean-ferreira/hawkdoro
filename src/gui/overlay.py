import tkinter as tk
from typing import Optional


class BreakOverlay:
    """
    Centered blocking dialog shown during the break phase.
    Displays a countdown timer and an emergency-unblock hint.
    """

    BG = "#1a1a2e"
    FG_TITLE = "#e0e0e0"
    FG_COUNTDOWN = "#f5c518"
    FG_HINT = "#555577"

    def __init__(self, root: tk.Tk, apply_icon=None):
        self._root = root
        self._apply_icon = apply_icon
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

        win.title("Hawkdoro — Break Time")
        win.configure(bg=self.BG)
        win.resizable(False, False)
        win.attributes("-topmost", True)
        if self._apply_icon:
            self._apply_icon(win)

        # --- layout ---
        win.columnconfigure(0, weight=1)

        tk.Label(
            win,
            text="BREAK TIME",
            font=("Segoe UI", 36, "bold"),
            fg=self.FG_TITLE,
            bg=self.BG,
        ).grid(row=0, column=0, pady=(30, 5))

        self._countdown_var = tk.StringVar(value=self._fmt(self._remaining))
        tk.Label(
            win,
            textvariable=self._countdown_var,
            font=("Segoe UI", 56, "bold"),
            fg=self.FG_COUNTDOWN,
            bg=self.BG,
        ).grid(row=1, column=0, pady=(0, 10))

        tk.Label(
            win,
            text="Step away and rest. Input is blocked.",
            font=("Segoe UI", 13),
            fg=self.FG_TITLE,
            bg=self.BG,
        ).grid(row=2, column=0, pady=(0, 5))

        tk.Label(
            win,
            text=f"Emergency unblock: {self._emergency_hotkey}",
            font=("Segoe UI", 10),
            fg=self.FG_HINT,
            bg=self.BG,
        ).grid(row=3, column=0, sticky="e", padx=20, pady=(0, 20))

        # center on screen after widgets are laid out
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        w = win.winfo_width()
        h = win.winfo_height()
        win.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

        win.grab_set()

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
