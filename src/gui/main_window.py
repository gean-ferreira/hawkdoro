import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from src.config import save_config
from src.timer import TimerState
from src.utils import format_time


class CircleButton(tk.Canvas):
    """
    Circular icon button drawn on a Canvas.
    Supports hover/press/disabled states with smooth color transitions.
    """

    def __init__(
        self,
        parent,
        text: str,
        size: int = 56,
        normal_bg: str = "#21262d",
        hover_bg: str = "#3d4a5c",
        disabled_bg: str = "#161b22",
        fg: str = "#e0e0e0",
        disabled_fg: str = "#3d4450",
        icon_hover_fg: Optional[str] = None,
        command: Optional[Callable] = None,
        bg_outer: str = "#0d1117",
    ):
        super().__init__(parent, width=size, height=size,
                         bg=bg_outer, highlightthickness=0, cursor="hand2")
        self._text = text
        self._size = size
        self._normal_bg = normal_bg
        self._hover_bg = hover_bg
        self._disabled_bg = disabled_bg
        self._fg = fg
        self._disabled_fg = disabled_fg
        self._icon_hover_fg = icon_hover_fg or fg
        self._command = command
        self._enabled = True
        self._hovering = False

        r = size - 2
        self._oval = self.create_oval(2, 2, r, r, fill=normal_bg, outline="")
        self._icon = self.create_text(
            size // 2 + 1, size // 2,
            text=text,
            font=("Segoe UI", 18),
            fill=fg,
        )

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_state(self, enabled: bool) -> None:
        self._enabled = enabled
        if enabled:
            self.itemconfig(self._oval, fill=self._normal_bg)
            self.itemconfig(self._icon, fill=self._fg)
            self.config(cursor="hand2")
        else:
            self._hovering = False
            self.itemconfig(self._oval, fill=self._disabled_bg)
            self.itemconfig(self._icon, fill=self._disabled_fg)
            self.config(cursor="")

    def _on_enter(self, _e) -> None:
        if not self._enabled:
            return
        self._hovering = True
        self.itemconfig(self._oval, fill=self._hover_bg)
        self.itemconfig(self._icon, fill=self._icon_hover_fg)

    def _on_leave(self, _e) -> None:
        self._hovering = False
        if not self._enabled:
            return
        self.itemconfig(self._oval, fill=self._normal_bg)
        self.itemconfig(self._icon, fill=self._fg)

    def _on_press(self, _e) -> None:
        if self._enabled:
            self.itemconfig(self._oval, fill=self._disabled_bg)

    def _on_release(self, _e) -> None:
        if not self._enabled:
            return
        fill = self._hover_bg if self._hovering else self._normal_bg
        icon_fill = self._icon_hover_fg if self._hovering else self._fg
        self.itemconfig(self._oval, fill=fill)
        self.itemconfig(self._icon, fill=icon_fill)
        if self._command:
            self._command()


class MainWindow:
    """
    Unified main window: timer display (left) + settings panel (right).
    Opened via tray double-click or "Open" menu item.
    Closing hides the window; the app continues running in the tray.
    """

    BG = "#1a1a2e"
    BG_LEFT = "#0d1117"
    BG_RIGHT = "#161b22"
    ACCENT = "#f5c518"
    TEXT = "#e0e0e0"
    TEXT_DIM = "#6e7681"
    BTN_BG = "#21262d"
    BTN_ACTIVE = "#30363d"
    SEP_COLOR = "#30363d"

    def __init__(
        self,
        root: tk.Tk,
        current_config: dict,
        on_start_stop: Callable,
        on_reset: Callable,
        on_config_save: Callable[[dict], None],
        on_export_stats: Callable[[str], None],
        apply_icon: Optional[Callable] = None,
    ):
        self._root = root
        self._cfg = dict(current_config)
        self._start_stop_cb = on_start_stop
        self._reset_cb = on_reset
        self._config_save_cb = on_config_save
        self._export_stats_cb = on_export_stats
        self._apply_icon = apply_icon
        self._win: Optional[tk.Toplevel] = None
        self._capturing_hotkey = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def show(self) -> None:
        if self._win is None:
            self._build()
        else:
            try:
                self._win.deiconify()
                self._win.lift()
                self._win.focus_force()
            except tk.TclError:
                self._win = None
                self._build()

    def hide(self) -> None:
        if self._win is not None:
            try:
                self._win.withdraw()
            except tk.TclError:
                pass

    def update_timer(self, state: TimerState, remaining: int, total: int) -> None:
        if self._win is None:
            return

        # Status badge
        if state == TimerState.WORKING:
            self._status_var.set("● Sessão de Trabalho")
            self._status_label.config(fg="#4caf50")
        elif state == TimerState.BREAK:
            self._status_var.set("● Pausa")
            self._status_label.config(fg=self.ACCENT)
        else:
            self._status_var.set("● Aguardando")
            self._status_label.config(fg=self.TEXT_DIM)

        # Countdown
        self._countdown_var.set(format_time(remaining))

        # Progress bar
        self._progress["value"] = ((total - remaining) / total * 100) if total > 0 else 0

        # Button states
        self._set_button_states(state)

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build(self) -> None:
        self._win = tk.Toplevel(self._root)
        win = self._win
        win.title("Hawkdoro")
        win.configure(bg=self.BG)
        win.resizable(False, False)
        win.protocol("WM_DELETE_WINDOW", self.hide)
        if self._apply_icon:
            self._apply_icon(win)

        style = ttk.Style(win)
        style.theme_use("default")
        style.configure(
            "Hawk.Horizontal.TProgressbar",
            troughcolor="#2a2a4a",
            background=self.ACCENT,
            thickness=6,
            borderwidth=0,
        )

        left = tk.Frame(win, bg=self.BG_LEFT)
        left.grid(row=0, column=0, sticky="nsew")

        tk.Frame(win, bg=self.SEP_COLOR, width=1).grid(row=0, column=1, sticky="ns")

        right = tk.Frame(win, bg=self.BG_RIGHT)
        right.grid(row=0, column=2, sticky="nsew")

        win.rowconfigure(0, weight=1)

        self._build_left(left)
        self._build_right(right)
        self._set_button_states(TimerState.IDLE)

        win.update_idletasks()
        self._center()

    def _build_left(self, frame: tk.Frame) -> None:
        frame.columnconfigure(0, weight=1)

        self._status_var = tk.StringVar(value="● Aguardando")
        self._status_label = tk.Label(
            frame,
            textvariable=self._status_var,
            font=("Segoe UI", 11),
            fg=self.TEXT_DIM,
            bg=self.BG_LEFT,
        )
        self._status_label.grid(row=0, column=0, pady=(32, 0))

        self._countdown_var = tk.StringVar(value="--:--")
        tk.Label(
            frame,
            textvariable=self._countdown_var,
            font=("Segoe UI", 60, "bold"),
            fg=self.ACCENT,
            bg=self.BG_LEFT,
        ).grid(row=1, column=0, pady=(6, 16), padx=40)

        prog_frame = tk.Frame(frame, bg=self.BG_LEFT)
        prog_frame.grid(row=2, column=0, sticky="ew", padx=32)
        self._progress = ttk.Progressbar(
            prog_frame,
            style="Hawk.Horizontal.TProgressbar",
            maximum=100,
            value=0,
            length=276,
        )
        self._progress.pack(fill="x")

        btn_frame = tk.Frame(frame, bg=self.BG_LEFT)
        btn_frame.grid(row=3, column=0, pady=(24, 36))

        BTN_SIZE = 56
        self._btn_start = CircleButton(
            btn_frame, "▶", BTN_SIZE,
            normal_bg="#21262d", hover_bg=self.ACCENT,
            disabled_bg="#161b22", fg=self.TEXT, disabled_fg="#3d4450",
            icon_hover_fg="#0d1117", command=self._start_stop_cb,
            bg_outer=self.BG_LEFT,
        )
        self._btn_start.grid(row=0, column=0, padx=7)

        self._btn_stop = CircleButton(
            btn_frame, "⏹", BTN_SIZE,
            normal_bg="#21262d", hover_bg="#3d4a5c",
            disabled_bg="#161b22", fg=self.TEXT, disabled_fg="#3d4450",
            command=self._start_stop_cb, bg_outer=self.BG_LEFT,
        )
        self._btn_stop.grid(row=0, column=1, padx=7)

        self._btn_reset = CircleButton(
            btn_frame, "↺", BTN_SIZE,
            normal_bg="#21262d", hover_bg="#3d4a5c",
            disabled_bg="#161b22", fg=self.TEXT, disabled_fg="#3d4450",
            command=self._reset_cb, bg_outer=self.BG_LEFT,
        )
        self._btn_reset.grid(row=0, column=2, padx=7)

    def _build_right(self, frame: tk.Frame) -> None:
        frame.columnconfigure(0, weight=1)

        tk.Label(
            frame,
            text="Configurações",
            font=("Segoe UI", 13, "bold"),
            fg=self.TEXT,
            bg=self.BG_RIGHT,
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 16))

        self._build_duration_settings(frame)
        self._build_hotkey_section(frame)
        self._build_action_buttons(frame)

    def _build_duration_settings(self, frame: tk.Frame) -> None:
        tk.Label(frame, text="Duração do Pomodoro", font=("Segoe UI", 10),
                 fg=self.TEXT_DIM, bg=self.BG_RIGHT).grid(
            row=1, column=0, sticky="w", padx=24, pady=(0, 4))
        self._work_var = tk.IntVar(value=self._cfg["work_duration_minutes"])
        self._build_stepper(frame, row=2, var=self._work_var, min_val=1, max_val=480)

        tk.Label(frame, text="Pausa Curta", font=("Segoe UI", 10),
                 fg=self.TEXT_DIM, bg=self.BG_RIGHT).grid(
            row=3, column=0, sticky="w", padx=24, pady=(14, 4))
        self._break_var = tk.IntVar(value=self._cfg["break_duration_minutes"])
        self._build_stepper(frame, row=4, var=self._break_var, min_val=1, max_val=120)

    def _build_hotkey_section(self, frame: tk.Frame) -> None:
        tk.Label(frame, text="Tecla de Emergência", font=("Segoe UI", 10),
                 fg=self.TEXT_DIM, bg=self.BG_RIGHT).grid(
            row=5, column=0, sticky="w", padx=24, pady=(14, 4))
        self._hotkey_var = tk.StringVar(value=self._cfg.get("emergency_hotkey", ""))
        entry = tk.Entry(
            frame,
            textvariable=self._hotkey_var,
            font=("Segoe UI", 10),
            fg=self.TEXT,
            bg="#0d1117",
            insertbackground=self.TEXT,
            relief="flat",
            highlightthickness=1,
            highlightcolor=self.ACCENT,
            highlightbackground=self.SEP_COLOR,
        )
        entry.grid(row=6, column=0, sticky="ew", padx=24, pady=(0, 2))
        entry.bind("<FocusIn>", self._on_hotkey_focus)
        entry.bind("<KeyPress>", self._capture_hotkey)

        tk.Label(frame, text="Clique no campo e pressione o combo",
                 font=("Segoe UI", 8), fg=self.TEXT_DIM, bg=self.BG_RIGHT).grid(
            row=7, column=0, sticky="w", padx=24)

    def _build_action_buttons(self, frame: tk.Frame) -> None:
        btn_frame = tk.Frame(frame, bg=self.BG_RIGHT)
        btn_frame.grid(row=8, column=0, sticky="w", padx=24, pady=(20, 28))

        btn_kw = dict(
            font=("Segoe UI", 10),
            fg=self.TEXT,
            bg=self.BTN_BG,
            activeforeground=self.TEXT,
            activebackground=self.BTN_ACTIVE,
            relief="flat",
            bd=0,
            padx=12,
            pady=5,
            cursor="hand2",
        )
        tk.Button(btn_frame, text="Exportar Stats…", command=self._handle_export, **btn_kw).pack(side="left", padx=(0, 8))
        tk.Button(btn_frame, text="Aplicar", command=self._handle_apply, **btn_kw).pack(side="left")

    def _build_stepper(self, frame: tk.Frame, row: int, var: tk.IntVar, min_val: int, max_val: int) -> None:
        f = tk.Frame(frame, bg=self.BG_RIGHT)
        f.grid(row=row, column=0, sticky="w", padx=24)

        btn_kw = dict(
            font=("Segoe UI", 13, "bold"),
            fg=self.TEXT,
            bg=self.BTN_BG,
            activeforeground=self.TEXT,
            activebackground=self.BTN_ACTIVE,
            relief="flat",
            bd=0,
            width=2,
            cursor="hand2",
        )
        tk.Button(f, text="−", command=lambda: self._step(var, -1, min_val, max_val), **btn_kw).pack(side="left")
        tk.Label(f, textvariable=var, font=("Segoe UI", 12), fg=self.ACCENT,
                 bg=self.BG_RIGHT, width=4).pack(side="left", padx=8)
        tk.Button(f, text="+", command=lambda: self._step(var, 1, min_val, max_val), **btn_kw).pack(side="left")
        tk.Label(f, text="min", font=("Segoe UI", 9), fg=self.TEXT_DIM,
                 bg=self.BG_RIGHT).pack(side="left", padx=(8, 0))

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _step(self, var: tk.IntVar, delta: int, min_val: int, max_val: int) -> None:
        val = var.get() + delta
        if min_val <= val <= max_val:
            var.set(val)

    def _set_button_states(self, state: TimerState) -> None:
        if not hasattr(self, "_btn_start"):
            return
        if state == TimerState.IDLE:
            self._btn_start.set_state(True)
            self._btn_stop.set_state(False)
            self._btn_reset.set_state(False)
        elif state == TimerState.WORKING:
            self._btn_start.set_state(False)
            self._btn_stop.set_state(True)
            self._btn_reset.set_state(True)
        else:  # BREAK
            self._btn_start.set_state(False)
            self._btn_stop.set_state(False)
            self._btn_reset.set_state(False)

    def _on_hotkey_focus(self, _event) -> None:
        self._capturing_hotkey = True
        self._hotkey_var.set("")

    _MOD_CTRL  = 0x4  # tkinter event.state bitmask for Control
    _MOD_SHIFT = 0x1  # tkinter event.state bitmask for Shift
    _MOD_ALT   = 0x8  # tkinter event.state bitmask for Alt

    def _capture_hotkey(self, event) -> str:
        if not self._capturing_hotkey:
            return
        parts = []
        if event.state & self._MOD_CTRL:
            parts.append("<ctrl>")
        if event.state & self._MOD_SHIFT:
            parts.append("<shift>")
        if event.state & self._MOD_ALT:
            parts.append("<alt>")
        key = event.keysym.lower()
        if key in ("control_l", "control_r", "shift_l", "shift_r", "alt_l", "alt_r"):
            return "break"
        parts.append(key)
        formatted = "+".join(parts)
        try:
            from pynput import keyboard as kb
            kb.HotKey.parse(formatted)
            self._hotkey_var.set(formatted)
        except Exception:
            self._hotkey_var.set("")
        self._capturing_hotkey = False
        return "break"

    def _handle_apply(self) -> None:
        new_cfg = dict(self._cfg)
        new_cfg["work_duration_minutes"] = self._work_var.get()
        new_cfg["break_duration_minutes"] = self._break_var.get()
        new_cfg["emergency_hotkey"] = self._hotkey_var.get().strip()
        try:
            save_config(new_cfg)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc), parent=self._win)
            return
        self._cfg = new_cfg
        self._config_save_cb(new_cfg)

    def _handle_export(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self._win,
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Exportar estatísticas",
        )
        if path:
            try:
                self._export_stats_cb(path)
                messagebox.showinfo("Concluído", f"Estatísticas salvas em:\n{path}", parent=self._win)
            except Exception as exc:
                messagebox.showerror("Erro ao exportar", str(exc), parent=self._win)

    def _center(self) -> None:
        if self._win is None:
            return
        w = self._win.winfo_width()
        h = self._win.winfo_height()
        sw = self._win.winfo_screenwidth()
        sh = self._win.winfo_screenheight()
        self._win.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")
