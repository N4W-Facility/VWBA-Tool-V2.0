"""Web interface in a native Windows window (pywebview + WebView2)."""
import logging
import os
from pathlib import Path

from ..core.paths import BASE

STATIC = BASE / "app" / "web" / "static"
TITLE = "Volumetric Water Benefit Accounting"


class WebUnavailable(Exception):
    """The window could not be opened: the classic interface can be used."""


def data_folder() -> Path:
    """%LOCALAPPDATA%\\MetaVWBA (log and browser profile)."""
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "MetaVWBA"
    root.mkdir(parents=True, exist_ok=True)
    return root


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
        window = webview.create_window(
            TITLE, url=(STATIC / "index.html").as_uri(), js_api=api,
            width=1440, height=900, min_size=(1000, 680), text_select=True)
        api._window = window
        window.events.shown += lambda: shown.append(True)
        webview.start(on_shown, window if on_shown else None, gui="edgechromium",
                      private_mode=False, storage_path=str(data_folder() / "webview"))
    except Exception as exc:
        if shown:
            raise
        logging.getLogger("vwba").exception("The web interface could not start")
        raise WebUnavailable(str(exc)) from exc
