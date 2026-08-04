"""
ORTA GUI - Backend bridge

This module does NOT reimplement any assistant logic. It reuses the
existing, working pieces exactly as they are:

    main.handle_command   -> rule-based command routing (commands.py)
    main.memory            -> the same persistent Memory() instance
    groq_client.ask_groq   -> the same LLM fallback used by voice mode

This mirrors what main.process() already does, minus the speak() call
(the GUI shows text instead of speaking it, though voice output can be
enabled per-message via speak_reply()).
"""

from __future__ import annotations

import traceback

import main as core  # existing, working voice-mode module (side-effect free to import)
from groq_client import ask_groq
from config import ASSISTANT_NAME


class OrtaBackend:
    """Thin wrapper so the GUI never has to know about command-routing
    or memory internals directly."""

    def __init__(self):
        self.memory = core.memory  # same Memory() instance main.py uses
        self.assistant_name = ASSISTANT_NAME

    def get_reply(self, user_text: str) -> str:
        """
        Runs the exact same pipeline as voice mode's process():
        1. try rule-based commands (commands.py) via main.handle_command
        2. fall back to the Groq LLM with memory context
        3. persist both turns to memory

        Safe to call from a background QThread (no Qt objects touched).
        """
        user_text = user_text.strip()
        if not user_text:
            return ""

        reply = None
        try:
            reply = core.handle_command(user_text)
        except Exception as e:  # noqa: BLE001 - never let a device-control bug crash the whole reply
            traceback.print_exc()
            detail = f"{type(e).__name__}: {e}" if str(e) else f"{type(e).__name__} (see server terminal for the full error)"
            reply = f"⚠️ That command hit an error: {detail}"

        if reply is None:
            history = self.memory.get_history_for_llm()
            try:
                reply = ask_groq(
                    user_text,
                    history,
                    self.memory.all_facts(),
                    self.memory.get_summary(),
                )
            except Exception as e:  # noqa: BLE001 - surface any provider error to the chat
                traceback.print_exc()
                reply = f"Sorry, I couldn't reach the AI provider: {e}"

        self.memory.add_message("user", user_text)
        self.memory.add_message("assistant", reply)
        return reply

    def get_reply_for_image(self, user_text: str, image_data_url: str) -> str:
        """Same pipeline as get_reply(), but for a message that has an
        attached image (web UI 'attach' button / GUI file upload). Always
        goes straight to the vision-capable Groq model - device-control
        commands don't apply to an attached image, so there's no need to
        try handle_command() first here.
        """
        from groq_client import ask_groq_vision

        user_text = (user_text or "").strip()
        history = self.memory.get_history_for_llm()
        try:
            reply = ask_groq_vision(
                user_text,
                image_data_url,
                history,
                self.memory.all_facts(),
                self.memory.get_summary(),
            )
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            reply = f"Sorry, I couldn't read that image: {e}"

        self.memory.add_message("user", user_text or "[image attached]")
        self.memory.add_message("assistant", reply)
        return reply

    def speak_reply(self, text: str):
        """Optional: route a reply through the existing edge-tts voice
        pipeline (voice.speak), same one used by main.py."""
        from voice import speak
        speak(text)

    def recent_history(self, limit: int = 200):
        """Returns stored conversation turns for populating the chat
        window on startup (so history survives app restarts)."""
        return self.memory.get_history_for_llm()[-limit:]
