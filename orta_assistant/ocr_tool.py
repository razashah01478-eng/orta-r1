"""
ORTA Assistant - OCR Tool (Phase 2)

Reads text out of images / screenshots using pytesseract (a wrapper
around the free, open-source Tesseract OCR engine).

Requires:
    pip install pytesseract pillow
    + the Tesseract binary itself installed on the OS
      (Windows: https://github.com/UB-Mannheim/tesseract/wiki,
       Mac: brew install tesseract, Linux: apt install tesseract-ocr)
"""

from __future__ import annotations

import glob
import os

from logger_setup import get_logger

log = get_logger(__name__)

_SCREENSHOT_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "ORTA_Screenshots")


def read_text_from_image(image_path: str) -> str:
    image_path = (image_path or "").strip()
    if not image_path or not os.path.exists(image_path):
        return f"'{image_path}' naam ki koi image nahi mili, sir."

    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return "'pip install pytesseract pillow' zaroori hai (Tesseract engine bhi install hona chahiye)."

    try:
        text = pytesseract.image_to_string(Image.open(image_path)).strip()
        if not text:
            return "Is image mein koi readable text nahi mila, sir."
        return f"Image mein yeh text hai:\n\n{text}"
    except Exception as e:
        return f"OCR nahi kar saka: {e}"


def read_text_from_latest_image() -> str:
    """Convenience wrapper: reads the most recently taken ORTA screenshot,
    used when the user says 'read this image'/'ocr' without a path."""
    if not os.path.isdir(_SCREENSHOT_DIR):
        return "Abhi tak koi ORTA screenshot nahi li gayi, sir. Pehle 'screenshot lo' bolein."

    files = sorted(
        glob.glob(os.path.join(_SCREENSHOT_DIR, "*.png")),
        key=os.path.getmtime, reverse=True,
    )
    if not files:
        return "Abhi tak koi ORTA screenshot nahi li gayi, sir."
    return read_text_from_image(files[0])
