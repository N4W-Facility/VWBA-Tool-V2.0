"""Web interface in a native Windows window (pywebview + WebView2)."""
import logging
import os
import sys
import threading
from pathlib import Path

from ..core.paths import BASE

STATIC = BASE / "app" / "web" / "static"
TITLE = "Volumetric Water Benefit Accounting"
WINDOW = (1440, 900)      # preferred size, in logical pixels (pywebview multiplies by the Windows scale)
MIN_WINDOW = (900, 560)


class WebUnavailable(Exception):
    """The window could not be opened (details in app.log)."""


def data_folder() -> Path:
    """%LOCALAPPDATA%\\MetaVWBA (log and browser profile)."""
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "MetaVWBA"
    root.mkdir(parents=True, exist_ok=True)
    return root


def available_area() -> tuple[int, int] | None:
    """Work area of the main screen (without taskbar) in logical pixels, or None.

    With Windows scaling (125 %, 150 %...) a 1920x1080 screen holds less than
    1440x900 logical pixels, so the window must be sized from the screen.
    """
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        rect = wintypes.RECT()
        if not ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):  # SPI_GETWORKAREA
            return None
        scale = ctypes.windll.user32.GetDpiForSystem() / 96 or 1
        return int((rect.right - rect.left) / scale), int((rect.bottom - rect.top) / scale)
    except (AttributeError, OSError):
        return None


def window_sizes(area: tuple[int, int] | None) -> tuple[tuple[int, int], tuple[int, int]]:
    """(size, minimum size) that fit in the area: at most 92 % of it."""
    if not area:
        return WINDOW, MIN_WINDOW
    fit = [min(want, int(have * 0.92)) for want, have in zip(WINDOW, area)]
    return tuple(fit), tuple(min(m, f) for m, f in zip(MIN_WINDOW, fit))


def run(on_shown=None) -> None:
    """Open the window and wait until it is closed.

    on_shown -- optional function(window), run in a thread once the window exists.
    """
    logging.basicConfig(filename=data_folder() / "app.log", level=logging.WARNING,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    shown = []
    try:
        import webview

        from .api import Api

        api = Api()
        # Launch Ollama in the background so the assistant is ready without delaying the window
        threading.Thread(target=api._start_assistant, daemon=True).start()
        (width, height), min_size = window_sizes(available_area())
        window = webview.create_window(
            TITLE, url=(STATIC / "index.html").as_uri(), js_api=api,
            width=width, height=height, min_size=min_size, text_select=True)
        api._window = window
        window.events.shown += lambda: shown.append(True)
        webview.start(on_shown, window if on_shown else None, gui="edgechromium",
                      private_mode=False, storage_path=str(data_folder() / "webview"))
    except Exception as exc:
        if shown:
            raise
        logging.getLogger("vwba").exception("The web interface could not start")
        raise WebUnavailable(str(exc)) from exc
