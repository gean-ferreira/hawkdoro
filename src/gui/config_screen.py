import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable, Optional

from src.config import DEFAULT_CONFIG, ConfigValidationError, save_config


class ConfigScreen(tk.Toplevel):
    """
    Settings window for hawkdoro.
    Opens as a modal Toplevel over the (withdrawn) main root.
    """

    def __init__(
        self,
        root: tk.Tk,
        current_config: dict,
        on_save: Callable[[dict], None],
        on_export_stats: Callable[[str], None],
    ):
        super().__init__(root)
        self._cfg = dict(current_config)
        self._on_save = on_save
        self._on_export_stats = on_export_stats

        self.title("hawkdoro — Settings")
        self.resizable(False, False)
        self.grab_set()
        self._build()
        self._center()

    def _build(self) -> None:
        pad = {"padx": 12, "pady": 6}

        tk.Label(self, text="Work duration (minutes):").grid(
            row=0, column=0, sticky="w", **pad
        )
        self._work_var = tk.IntVar(value=self._cfg["work_duration_minutes"])
        tk.Spinbox(self, from_=1, to=480, textvariable=self._work_var, width=8).grid(
            row=0, column=1, sticky="w", **pad
        )

        tk.Label(self, text="Break duration (minutes):").grid(
            row=1, column=0, sticky="w", **pad
        )
        self._break_var = tk.IntVar(value=self._cfg["break_duration_minutes"])
        tk.Spinbox(self, from_=1, to=120, textvariable=self._break_var, width=8).grid(
            row=1, column=1, sticky="w", **pad
        )

        tk.Label(self, text="Emergency hotkey:").grid(
            row=2, column=0, sticky="w", **pad
        )
        self._hotkey_var = tk.StringVar(value=self._cfg["emergency_hotkey"])
        hotkey_entry = tk.Entry(self, textvariable=self._hotkey_var, width=22)
        hotkey_entry.grid(row=2, column=1, sticky="w", **pad)
        hotkey_entry.bind("<FocusIn>", self._on_hotkey_focus)
        hotkey_entry.bind("<KeyPress>", self._capture_hotkey)
        tk.Label(self, text="(click field and press a combo)", font=("Segoe UI", 8), fg="grey").grid(
            row=3, column=1, sticky="w", padx=12
        )

        self._overlay_var = tk.BooleanVar(value=self._cfg["show_overlay"])
        tk.Checkbutton(self, text="Show fullscreen overlay during break", variable=self._overlay_var).grid(
            row=4, column=0, columnspan=2, sticky="w", **pad
        )

        self._stats_var = tk.BooleanVar(value=self._cfg["stats_enabled"])
        tk.Checkbutton(self, text="Enable session statistics", variable=self._stats_var).grid(
            row=5, column=0, columnspan=2, sticky="w", **pad
        )

        btn_frame = tk.Frame(self)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=12, padx=12, sticky="e")

        tk.Button(btn_frame, text="Export Stats…", command=self._export_stats).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Reset to defaults", command=self._reset_defaults).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Save", command=self._save, default="active").pack(side="left", padx=4)

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())

    _capturing = False

    def _on_hotkey_focus(self, event) -> None:
        self._capturing = True
        self._hotkey_var.set("")

    def _capture_hotkey(self, event) -> str:
        if not self._capturing:
            return
        parts = []
        if event.state & 0x4:
            parts.append("<ctrl>")
        if event.state & 0x1:
            parts.append("<shift>")
        if event.state & 0x8:
            parts.append("<alt>")
        key = event.keysym.lower()
        if key in ("control_l", "control_r", "shift_l", "shift_r", "alt_l", "alt_r"):
            return "break"
        parts.append(key)
        self._hotkey_var.set("+".join(parts))
        self._capturing = False
        return "break"

    def _save(self) -> None:
        new_cfg = dict(self._cfg)
        new_cfg["work_duration_minutes"] = self._work_var.get()
        new_cfg["break_duration_minutes"] = self._break_var.get()
        new_cfg["emergency_hotkey"] = self._hotkey_var.get().strip()
        new_cfg["show_overlay"] = self._overlay_var.get()
        new_cfg["stats_enabled"] = self._stats_var.get()

        try:
            save_config(new_cfg)
        except ConfigValidationError as exc:
            messagebox.showerror("Invalid settings", str(exc), parent=self)
            return

        self._on_save(new_cfg)
        self.destroy()

    def _reset_defaults(self) -> None:
        self._work_var.set(DEFAULT_CONFIG["work_duration_minutes"])
        self._break_var.set(DEFAULT_CONFIG["break_duration_minutes"])
        self._hotkey_var.set(DEFAULT_CONFIG["emergency_hotkey"])
        self._overlay_var.set(DEFAULT_CONFIG["show_overlay"])
        self._stats_var.set(DEFAULT_CONFIG["stats_enabled"])

    def _export_stats(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Export statistics",
        )
        if path:
            try:
                self._on_export_stats(path)
                messagebox.showinfo("Export complete", f"Stats saved to:\n{path}", parent=self)
            except Exception as exc:
                messagebox.showerror("Export failed", str(exc), parent=self)

    def _center(self) -> None:
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"+{x}+{y}")
