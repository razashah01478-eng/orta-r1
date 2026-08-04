"""
ORTA Assistant - GUI Entry Point (Phase 2)
Run: python gui_app.py

This launches the new PySide6 desktop app. It does not replace or
modify voice mode (main.py) or text mode (text_mode.py) -- both still
work exactly as before and can be run independently. The GUI reuses
the same command router, memory store, and Groq client under the hood,
so anything you taught ORTA in one mode is available in the others.
"""

import sys

from PySide6.QtWidgets import QApplication

from config import GROQ_API_KEY
from logger_setup import get_logger
from gui.main_window import MainWindow

log = get_logger(__name__)


def main():
    if not GROQ_API_KEY:
        log.error("GROQ_API_KEY missing. Add it to your .env file:")
        log.error("GROQ_API_KEY=your_key_here")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setApplicationName("ORTA")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
