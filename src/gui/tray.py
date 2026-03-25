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
    Double-clicking the tray icon (or "Open" menu item) calls on_open.
    """

    def __init__(
        self,
        root,
        on_open: Callable,
        on_start_stop: Callable,
        on_skip_break: Callable,
        on_quit: Callable,
        icon_path: Optional[str] = None,
    ):
        self._root = root
        self._on_open = on_open
        self._on_start_stop = on_start_stop
        self._on_skip_break = on_skip_break
        self._on_quit = on_quit
        self._icon_path = icon_path
        self._icon: Optional["pystray.Icon"] = None

    def start(self) -> None:
        if pystray is None:
            print("[Hawkdoro] pystray indisponível — sem ícone na bandeja.")
            return

        image = self._load_icon()
        menu = pystray.Menu(
            pystray.MenuItem("Abrir", self._cb_open, default=True),
            pystray.MenuItem("Iniciar / Parar", self._cb_start_stop),
            pystray.MenuItem("Pular Pausa", self._cb_skip_break),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Sair", self._cb_quit),
        )
        self._icon = pystray.Icon("Hawkdoro", image, "Hawkdoro — Aguardando", menu)
        thread = threading.Thread(target=self._icon.run, daemon=True)
        thread.start()

    def stop(self) -> None:
        if self._icon is not None:
            self._icon.stop()
            self._icon = None

    def update_tooltip(self, text: str) -> None:
        if self._icon is not None:
            self._icon.title = text

    def _cb_open(self, icon, item):
        self._root.after(0, self._on_open)

    def _cb_start_stop(self, icon, item):
        self._root.after(0, self._on_start_stop)

    def _cb_skip_break(self, icon, item):
        self._root.after(0, self._on_skip_break)

    def _cb_quit(self, icon, item):
        self._root.after(0, self._on_quit)

    def _load_icon(self) -> "Image.Image":
        if self._icon_path:
            try:
                img = Image.open(self._icon_path).convert("RGBA")
                img = img.resize((256, 256), Image.LANCZOS)
                return img
            except Exception:
                pass
        return _make_default_icon()
