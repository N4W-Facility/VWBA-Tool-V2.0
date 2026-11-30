"""Entry point for the Water Benefit Accounting application."""
import sys
from pathlib import Path

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).parent))

from app.ui.app_window import AppWindow

# python main.py
if __name__ == "__main__":
    app = AppWindow()
    app.mainloop()
