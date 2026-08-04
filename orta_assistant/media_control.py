"""
ORTA Assistant - Media Control Tool (Phase 2)

Sends OS-level media keys (play/pause, next, previous) so ORTA can
control whatever media player currently has focus / registered itself
as the system media handler (Spotify, YouTube in browser, etc), without
needing per-app integration.

Uses pyautogui (already a project dependency for screenshots), which
maps these to real virtual-key codes on Windows/Mac/Linux.
"""

from __future__ import annotations

from logger_setup import get_logger

log = get_logger(__name__)


def _press(key: str) -> bool:
    try:
        import pyautogui
        pyautogui.press(key)
        return True
    except ImportError:
        return False
    except Exception as e:
        log.warning("Media key '%s' failed: %s", key, e)
        return False


def play_pause() -> str:
    if _press("playpause"):
        return "Media play/pause kar diya, sir."
    return "'pip install pyautogui' zaroori hai media control ke liye."


def next_track() -> str:
    if _press("nexttrack"):
        return "Agla track chala raha hoon, sir."
    return "'pip install pyautogui' zaroori hai media control ke liye."


def previous_track() -> str:
    if _press("prevtrack"):
        return "Pichla track chala raha hoon, sir."
    return "'pip install pyautogui' zaroori hai media control ke liye."
