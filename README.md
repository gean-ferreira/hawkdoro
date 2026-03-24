# Hawkdoro 🦅

A Pomodoro-style productivity timer that lives in your system tray. It monitors your keyboard and mouse activity, automatically starts a focus session on your first interaction, and blocks all input when the session ends — forcing you to take a real break.

---

## How it works

1. **Launch the app** — it hides in the system tray, waiting silently.
2. **Start working** — the moment you press a key or move the mouse, a 25-minute countdown begins.
3. **Session ends** — the screen is covered by a fullscreen break overlay and all input is blocked.
4. **Take your break** — after 5 minutes, input is automatically restored and the next cycle begins.
5. **Emergency unblock** — if you need to get back immediately, press `Ctrl+Shift+E` at any time.

---

## Requirements

- **Python 3.10+**
- **Windows 10/11** (primary support; macOS and Linux are also supported with minor caveats)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/Hawkdoro.git
cd Hawkdoro
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
```

Activate it:

- **Windows:** `.venv\Scripts\activate`
- **macOS/Linux:** `source .venv/bin/activate`

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
python -m src.main
```

A hawk icon will appear in your system tray. That's it — Hawkdoro is running.

---

## Usage

### Starting a session

Hawkdoro starts automatically on your first keyboard or mouse interaction. You don't need to press any button — just start working.

The tray tooltip updates in real time:

| Tooltip                                           | Meaning                        |
| ------------------------------------------------- | ------------------------------ |
| `Hawkdoro — Idle — waiting for first interaction` | Ready, monitoring for activity |
| `Hawkdoro — Working — 24:32`                      | Focus session in progress      |
| `Hawkdoro — Break — 04:58`                        | Break phase, input is blocked  |

### System tray menu

Right-click the tray icon to access:

| Option           | Action                                          |
| ---------------- | ----------------------------------------------- |
| **Show Config**  | Open the settings window                        |
| **Start / Stop** | Manually start or cancel the current session    |
| **Skip Break**   | Immediately end the break and restore input     |
| **Quit**         | Exit the app (input is always restored on exit) |

### Emergency unblock

Press **`Ctrl+Shift+E`** at any time — even while input is blocked — to immediately end the break and restore full control. This hotkey is configurable in settings.

---

## Configuration

Open settings via the tray icon → **Show Config**.

| Setting                 | Default        | Description                           |
| ----------------------- | -------------- | ------------------------------------- |
| Work duration           | 25 min         | Length of each focus session          |
| Break duration          | 5 min          | Length of each forced break           |
| Emergency hotkey        | `Ctrl+Shift+E` | Global hotkey to unblock immediately  |
| Show fullscreen overlay | On             | Display the break screen when blocked |
| Enable statistics       | On             | Track and save your session history   |

To change the emergency hotkey: click the hotkey field and press the key combination you want to use.

Settings are saved automatically to:

- **Windows:** `%APPDATA%\Hawkdoro\config.json`
- **macOS:** `~/Library/Application Support/Hawkdoro/config.json`
- **Linux:** `~/.config/Hawkdoro/config.json`

### Exporting statistics

In the settings window, click **Export Stats…** to save your session history as a CSV file. Each row contains:

- Date and time
- Work minutes completed
- Break minutes completed
- Whether the session completed naturally
- Whether the emergency hotkey was used

---

## Platform notes

### Windows

Full support. Input blocking uses the native `BlockInput` API — no admin rights required.

### macOS

Input blocking requires **Accessibility permission**. On first run, go to:

> System Settings → Privacy & Security → Accessibility → enable Hawkdoro

### Linux (X11)

Input blocking uses `xinput`. Make sure it is installed:

```bash
sudo apt install xinput   # Debian/Ubuntu
sudo pacman -S xorg-xinput  # Arch
```

Wayland is not supported in v1.

---

## Building a standalone executable

To generate a single `.exe` (Windows) that runs without Python installed:

```bash
pip install pyinstaller
pyinstaller Hawkdoro.spec --clean
```

The executable will be at `dist/Hawkdoro.exe`.

> **Note:** Some antivirus tools may flag PyInstaller executables. This is a known false positive. The `--noupx` flag in the spec file reduces this likelihood.

---

## Running tests

```bash
python -m pytest tests/ -v
```

---

## Project structure

```
Hawkdoro/
├── Hawkdoro/
│   ├── main.py           — Entry point
│   ├── config.py         — Config load/save/validation
│   ├── timer.py          — Pomodoro state machine
│   ├── monitor.py        — Keyboard/mouse interaction detector
│   ├── hotkey.py         — Global emergency hotkey
│   ├── blocker.py        — System-wide input blocking
│   ├── stats.py          — Session statistics
│   └── gui/
│       ├── app.py        — Main application wiring
│       ├── overlay.py    — Fullscreen break overlay
│       ├── tray.py       — System tray icon
│       └── config_screen.py — Settings window
├── tests/
├── assets/
├── requirements.txt
└── Hawkdoro.spec         — PyInstaller packaging config
```

---

## License

MIT
