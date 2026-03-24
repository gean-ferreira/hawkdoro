import tkinter as tk

from src.gui.app import HawkdoroApp


def main() -> None:
    root = tk.Tk()
    app = HawkdoroApp(root)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app._on_close()


if __name__ == "__main__":
    main()
