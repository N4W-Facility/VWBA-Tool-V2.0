"""Entry point for the Water Benefit Accounting application.

The web interface is used by default. The classic one (customtkinter) opens if
the web window cannot start, or with the variable VWBA_UI=classic.
"""
import ctypes
import os
import sys
from pathlib import Path

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).parent))

import app  # noqa: F401  (adds the environment libraries to PATH before numpy)


def _enable_dpi_awareness() -> None:
    """Avoid blurry text on scaled Windows screens."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            pass


def _run_classic() -> None:
    from app.ui.app_window import AppWindow

    AppWindow().mainloop()


def main() -> None:
    _enable_dpi_awareness()
    if os.environ.get("VWBA_UI", "").lower() == "classic":
        _run_classic()
        return
    from app import web

    try:
        web.run()
    except web.WebUnavailable:
        _run_classic()


# python main.py
if __name__ == "__main__":
    main()
