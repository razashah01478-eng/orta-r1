"""
ORTA Assistant - Logging Setup
Ek central logger jo console AND ek rotating log file dono mein likhta hai,
taake crash/bug ke baad bhi pichla record dekha ja sake (sirf print() ki
bajaye, jo restart hote hi kho jata tha).
"""

import logging
import os
from logging.handlers import RotatingFileHandler

_LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
_LOG_FILE = os.path.join(_LOG_DIR, "orta.log")

_configured = False


def get_logger(name: str = "orta") -> logging.Logger:
    """Shared logger banata hai (ya wapas deta hai agar pehle se ban chuka ho).
    Console par INFO+ dikhata hai, file mein DEBUG+ save karta hai (5MB x 3 rotate)."""
    global _configured
    logger = logging.getLogger(name)

    if not _configured:
        os.makedirs(_LOG_DIR, exist_ok=True)
        logger.setLevel(logging.DEBUG)

        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        console = logging.StreamHandler()
        console.setLevel(logging.INFO)
        console.setFormatter(fmt)
        logger.addHandler(console)

        file_handler = RotatingFileHandler(
            _LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)

        _configured = True

    return logger
