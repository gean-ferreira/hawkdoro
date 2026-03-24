import os
import sys
import tkinter as tk

from src.blocker import InputBlocker
from src.config import load_config
from src.hotkey import EmergencyHotkey
from src.monitor import InteractionMonitor
from src.stats import export_csv, record_session
from src.timer import PomodoroTimer, TimerState
from src.gui.overlay import BreakOverlay
from src.gui.tray import TrayIcon
from src.gui.main_window import MainWindow


def _resource_path(relative: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        # dev mode: go up from src/gui/ to project root
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, relative)


class HawkdoroApp:
    """
    Central application class.
    Owns the tk.Tk root (kept withdrawn — UI lives in the system tray).
    Wires all components and routes cross-thread callbacks via root.after().
    """

    def __init__(self, root: tk.Tk):
        self._root = root
        self._root.withdraw()
        self._root.title("Hawkdoro")
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._set_app_icon()

        self._cfg = load_config()
        self._work_elapsed = 0.0
        self._break_elapsed = 0.0

        self._blocker = InputBlocker()
        self._overlay = BreakOverlay(self._root, apply_icon=self.apply_icon)

        self._timer = PomodoroTimer(
            root=self._root,
            work_seconds=self._cfg["work_duration_minutes"] * 60,
            break_seconds=self._cfg["break_duration_minutes"] * 60,
            on_work_start=self._on_work_start,
            on_work_end=self._on_work_end,
            on_break_start=self._on_break_start,
            on_break_end=self._on_break_end,
            on_tick=self._on_tick,
        )

        self._monitor = InteractionMonitor(
            on_first_interaction=lambda: self._root.after(0, self._on_first_interaction)
        )

        hotkey_combo = self._cfg.get("emergency_hotkey", "<ctrl>+<shift>+e")
        self._hotkey = EmergencyHotkey(
            combo=hotkey_combo,
            callback=lambda: self._root.after(0, self._on_emergency),
        )

        self._main_window = MainWindow(
            root=self._root,
            current_config=self._cfg,
            on_start_stop=self._on_tray_start_stop,
            on_reset=self._on_reset,
            on_config_save=self._apply_config,
            on_export_stats=export_csv,
            apply_icon=self.apply_icon,
        )

        icon_path = _resource_path(os.path.join("assets", "icon.png"))
        if not os.path.exists(icon_path):
            icon_path = None

        self._tray = TrayIcon(
            root=self._root,
            on_open=self._main_window.show,
            on_start_stop=self._on_tray_start_stop,
            on_skip_break=self._on_emergency,
            on_quit=self._on_close,
            icon_path=icon_path,
        )

        self._tray.start()
        self._hotkey.start()
        self._monitor.start()

        self._update_tray("Idle — waiting for first interaction")

    def _set_app_icon(self) -> None:
        ico_path = _resource_path(os.path.join("assets", "icon.ico"))
        png_path = _resource_path(os.path.join("assets", "icon.png"))
        self._ico_path = ico_path if os.path.exists(ico_path) else None
        self._png_path = png_path if os.path.exists(png_path) else None

    def apply_icon(self, win: tk.Wm) -> None:
        """Apply hawk icon to any Toplevel or root window."""
        try:
            from PIL import Image, ImageTk
            path = self._png_path or self._ico_path
            if path:
                img = Image.open(path).resize((256, 256), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                win.iconphoto(False, photo)
                win._icon_photo = photo  # type: ignore[attr-defined]
        except Exception:
            pass

    def _on_first_interaction(self) -> None:
        if self._timer.state == TimerState.IDLE:
            self._timer.start_work_phase()

    def _on_work_start(self) -> None:
        self._work_elapsed = 0.0
        total = self._cfg["work_duration_minutes"] * 60
        self._update_tray(f"Working — {self._fmt(self._timer.remaining)}")
        self._main_window.update_timer(TimerState.WORKING, self._timer.remaining, total)

    def _on_work_end(self) -> None:
        self._work_elapsed = self._cfg["work_duration_minutes"] * 60.0
        hotkey_combo = self._cfg.get("emergency_hotkey", "<ctrl>+<shift>+e")
        self._blocker.block(
            emergency_hotkey=hotkey_combo,
            emergency_callback=lambda: self._root.after(0, self._on_emergency),
        )
        if self._cfg.get("show_overlay", True):
            self._overlay.show(
                self._cfg["break_duration_minutes"] * 60,
                emergency_hotkey=hotkey_combo,
            )
        self._monitor.stop()
        self._update_tray("Break — input blocked")

    def _on_break_start(self) -> None:
        self._break_elapsed = 0.0
        total = self._cfg["break_duration_minutes"] * 60
        self._main_window.update_timer(TimerState.BREAK, total, total)

    def _on_break_end(self) -> None:
        self._break_elapsed = self._cfg["break_duration_minutes"] * 60.0
        self._finish_break(emergency=False)

    def _on_tick(self, remaining: int) -> None:
        state = self._timer.state
        if state == TimerState.WORKING:
            total = self._cfg["work_duration_minutes"] * 60
            self._update_tray(f"Working — {self._fmt(remaining)}")
            self._main_window.update_timer(state, remaining, total)
        elif state == TimerState.BREAK:
            total = self._cfg["break_duration_minutes"] * 60
            self._update_tray(f"Break — {self._fmt(remaining)}")
            self._main_window.update_timer(state, remaining, total)

    def _on_emergency(self) -> None:
        if self._timer.state == TimerState.BREAK or self._blocker.is_blocked:
            self._timer.skip_break()
            self._finish_break(emergency=True)

    def _finish_break(self, emergency: bool) -> None:
        self._blocker.unblock()
        self._overlay.hide()
        self._timer.reset()

        if self._cfg.get("stats_enabled", True):
            record_session(
                work_minutes=self._work_elapsed / 60.0,
                break_minutes=self._break_elapsed / 60.0,
                completed=not emergency,
                emergency_used=emergency,
            )

        self._monitor.start()
        self._main_window.update_timer(TimerState.IDLE, 0, 0)
        self._update_tray("Idle — waiting for first interaction")

    def _on_tray_start_stop(self) -> None:
        if self._timer.state == TimerState.IDLE:
            self._timer.start_work_phase()
        else:
            self._on_reset()

    def _on_reset(self) -> None:
        if self._timer.state != TimerState.IDLE:
            self._timer.stop()
            self._blocker.unblock()
            self._overlay.hide()
            self._monitor.start()
            self._main_window.update_timer(TimerState.IDLE, 0, 0)
            self._update_tray("Idle — waiting for first interaction")

    def _apply_config(self, new_cfg: dict) -> None:
        self._cfg = new_cfg
        self._timer.update_durations(
            work_seconds=new_cfg["work_duration_minutes"] * 60,
            break_seconds=new_cfg["break_duration_minutes"] * 60,
        )
        self._hotkey.update_combo(new_cfg["emergency_hotkey"])

    def _on_close(self) -> None:
        self._blocker.unblock()
        self._hotkey.stop()
        self._monitor.stop()
        self._tray.stop()
        self._root.destroy()

    def _update_tray(self, text: str) -> None:
        self._tray.update_tooltip(f"Hawkdoro — {text}")

    @staticmethod
    def _fmt(seconds: int) -> str:
        m, s = divmod(max(0, seconds), 60)
        return f"{m:02d}:{s:02d}"
