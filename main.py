"""Entry point for the Water Benefit Accounting application.

The interface is a web page in a native window (pywebview + WebView2).
"""
import ctypes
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


def _show_error(text: str) -> None:
    """Tell the user why the window did not open (pythonw has no console)."""
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(None, text, "Volumetric Water Benefit Accounting", 0x10)
    else:
        print(text, file=sys.stderr)


def main() -> None:
    _enable_dpi_awareness()
    from app import web

    try:
        web.run()
    except web.WebUnavailable:
        _show_error("The application window could not be opened.\n\n"
                    "Check that Microsoft Edge WebView2 Runtime is installed.\n"
                    f"Details: {web.data_folder() / 'app.log'}")
        sys.exit(1)


# python main.py
if __name__ == "__main__":
    main()
