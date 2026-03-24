import tkinter as tk
from typing import Optional


class WorkTimerWindow:
    """
    Small floating window showing the remaining work-phase countdown.
    Opened on demand via tray → "Show Timer". Closing it doesn't stop the timer.
    """

    BG = "#1a1a2e"
    FG_TITLE = "#e0e0e0"
    FG_COUNTDOWN = "#f5c518"

    def __init__(self, root: tk.Tk):
        self._root = root
        self._win: Optional[tk.Toplevel] = None
        self._countdown_var: Optional[tk.StringVar] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def is_open(self) -> bool:
        return self._win is not None

    def show(self) -> None:
        if self._win is not None:
            try:
                self._win.lift()
                return
            except tk.TclError:
                self._win = None

        self._build_window()

    def hide(self) -> None:
        if self._win is not None:
            try:
                self._win.destroy()
            except tk.TclError:
                pass
            self._win = None
            self._countdown_var = None

    def update(self, remaining: int) -> None:
        if self._countdown_var is not None:
            self._countdown_var.set(self._fmt(remaining))

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _build_window(self) -> None:
        self._win = tk.Toplevel(self._root)
        win = self._win

        win.title("hawkdoro — Working")
        win.configure(bg=self.BG)
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", self.hide)

        win.columnconfigure(0, weight=1)

        tk.Label(
            win,
            text="WORKING",
            font=("Segoe UI", 14, "bold"),
            fg=self.FG_TITLE,
            bg=self.BG,
        ).grid(row=0, column=0, pady=(16, 4), padx=40)

        self._countdown_var = tk.StringVar(value="--:--")
        tk.Label(
            win,
            textvariable=self._countdown_var,
            font=("Segoe UI", 42, "bold"),
            fg=self.FG_COUNTDOWN,
            bg=self.BG,
        ).grid(row=1, column=0, pady=(0, 16), padx=40)

        # center on screen
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        w = win.winfo_width()
        h = win.winfo_height()
        win.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    @staticmethod
    def _fmt(seconds: int) -> str:
        m, s = divmod(max(0, seconds), 60)
        return f"{m:02d}:{s:02d}"
