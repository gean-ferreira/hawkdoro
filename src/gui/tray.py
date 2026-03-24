import threading
from typing import Callable, Optional

try:
    import pystray
    from PIL import Image, ImageDraw
except ImportError:
    pystray = None  # type: ignore
    Image = None    # type: ignore
    ImageDraw = None  # type: ignore


def _make_default_icon() -> "Image.Image":
    """Generate a simple hawk-eye icon when no assets/icon.png is found."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, 60, 60], fill="#1a1a2e")
    draw.ellipse([18, 18, 46, 46], fill="#f5c518")
    draw.ellipse([26, 26, 38, 38], fill="#1a1a2e")
    return img


class TrayIcon:
    """
    System tray icon using pystray.
    Runs in its own daemon thread. All GUI callbacks are routed via root.after.
    """

    def __init__(
        self,
        root,
        on_show_config: Callable,
        on_start_stop: Callable,
        on_skip_break: Callable,
        on_quit: Callable,
        on_show_timer: Callable,
        icon_path: Optional[str] = None,
    ):
        self._root = root
        self._on_show_config = on_show_config
        self._on_start_stop = on_start_stop
        self._on_skip_break = on_skip_break
        self._on_quit = on_quit
        self._on_show_timer = on_show_timer
        self._icon_path = icon_path
        self._icon: Optional["pystray.Icon"] = None

    def start(self) -> None:
        if pystray is None:
            print("[hawkdoro] pystray not available — no tray icon.")
            return

        image = self._load_icon()
        menu = pystray.Menu(
            pystray.MenuItem("Show Timer", self._cb_show_timer),
            pystray.MenuItem("Show Config", self._cb_show_config),
            pystray.MenuItem("Start / Stop", self._cb_start_stop),
            pystray.MenuItem("Skip Break", self._cb_skip_break),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self._cb_quit),
        )
        self._icon = pystray.Icon("hawkdoro", image, "hawkdoro — Idle", menu)
        thread = threading.Thread(target=self._icon.run, daemon=True)
        thread.start()

    def stop(self) -> None:
        if self._icon is not None:
            self._icon.stop()
            self._icon = None

    def update_tooltip(self, text: str) -> None:
        if self._icon is not None:
            self._icon.title = text

    def _cb_show_timer(self, icon, item):
        self._root.after(0, self._on_show_timer)

    def _cb_show_config(self, icon, item):
        self._root.after(0, self._on_show_config)

    def _cb_start_stop(self, icon, item):
        self._root.after(0, self._on_start_stop)

    def _cb_skip_break(self, icon, item):
        self._root.after(0, self._on_skip_break)

    def _cb_quit(self, icon, item):
        self._root.after(0, self._on_quit)

    def _load_icon(self) -> "Image.Image":
        if self._icon_path:
            try:
                return Image.open(self._icon_path)
            except Exception:
                pass
        return _make_default_icon()
