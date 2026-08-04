"""
ORTA Assistant - Text Mode
Agar mic/PyAudio set up nahi hai, ya aap sirf type karke test karna chahte hain,
to yeh chalayein: python text_mode.py

Voice reply abhi bhi bolegi (agar speakers hain), sirf input keyboard se hoga.
"""

import sys

from config import ASSISTANT_NAME, GROQ_API_KEY
from voice import speak
from groq_client import ask_groq
from logger_setup import get_logger
import main as voice_logic

log = get_logger(__name__)

# BUG FIX: pehle yahan Memory() dobara banayi jaati thi, jab ke `main` module
# import hote hi apni khud ki Memory() bhi bana chuka hota tha. Dono same
# memory_store.json file ko parallel read/write karte thay - faltu I/O aur
# potential race condition. Ab hum sirf `main.memory` reuse karte hain.
memory = voice_logic.memory


def run_text_mode():
    if not GROQ_API_KEY:
        print("GROQ_API_KEY missing hai. '.env' file mein apni key daalein.")
        sys.exit(1)

    print(f"=== {ASSISTANT_NAME} - Text Mode === ('exit' likh kar band karein)")
    print(f"{ASSISTANT_NAME}: Jee sir, main sun raha hoon.")

    while True:
        try:
            text = input("\nAap: ").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{ASSISTANT_NAME}: Allah Hafiz.")
            break

        if not text:
            continue
        if text.lower() in ("exit", "quit", "band ho jao", "bye"):
            print(f"{ASSISTANT_NAME}: Allah Hafiz.")
            break

        reply = voice_logic.handle_command(text)
        if reply is None:
            history = memory.get_history_for_llm()
            try:
                reply = ask_groq(text, history, memory.all_facts(), memory.get_summary())
            except Exception as e:
                reply = f"Maazrat, Groq se jawab nahi mil saka: {e}"

        memory.add_message("user", text)
        memory.add_message("assistant", reply)
        print(f"{ASSISTANT_NAME}: {reply}")

        try:
            speak(reply)
        except Exception:
            pass  # agar speakers/audio na ho to bhi chalta rahe


if __name__ == "__main__":
    run_text_mode()
