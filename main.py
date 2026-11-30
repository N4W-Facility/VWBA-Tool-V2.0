"""Entry point for the Water Benefit Accounting application."""
import ctypes
import sys
from pathlib import Path

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).parent))

from app.ui.app_window import AppWindow


def _enable_dpi_awareness() -> None:
    """Avoid blurry text on scaled Windows screens."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            pass


# python main.py
if __name__ == "__main__":
    _enable_dpi_awareness()
    app = AppWindow()
    app.mainloop()
