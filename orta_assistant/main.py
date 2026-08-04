"""
ORTA Assistant - Main Entry Point (Voice Mode)
Chalane ka tareeqa: python main.py
Phir bolein: "Orta, ..." - jaisa bhi command ya sawaal ho.
"""

import re
import sys

from config import ASSISTANT_NAME, GROQ_API_KEY
from memory import Memory
from voice import speak
from listen import listen
from groq_client import ask_groq
from logger_setup import get_logger
import commands
import intent_engine
import tool_router

log = get_logger(__name__)

memory = Memory()

# BUG FIX: pehle yeh phrases poori recognized sentence mein substring ke
# tor par dhoonde jaate thay, wake word ke bagair bhi. Is se "I want to
# quit my job" jaisi koi bhi sentence jis mein "quit" aata tha, ORTA ko
# band kar deti thi. Ab exit sirf tab detect hota hai jab wake word ("orta")
# BHI usi sentence mein mojood ho - is se accidental shutdown nahi hota.
EXIT_PHRASES = [
    "band ho jao", "exit orta", "quit", "bye orta",
    "stop listening", "orta band ho jao", "orta bye",
]

# Roman Urdu word order zyada tar "[object] [verb] [karo/do]" hota hai
# (e.g. "notepad khol do" = "open notepad"), jabke English order
# "[verb] [object]" hota hai (e.g. "open notepad"). Isliye substring-replace
# ki bajaye TOKEN-based approach use karte hain: sentence ko words mein
# todo, jo bhi "filler/verb" words hain unhe hata do, jo bache woh hamara
# object/query hai. Yeh dono word-orders ke liye kaam karta hai aur
# "per" ke andar "pe" jaisa substring-match bug bhi nahi hone deta.
_COMMON_VERB_FILLERS = {
    "karo", "kar", "kro", "do", "dijiye", "kijiye", "dena", "den",
    "please", "plz", "zara", "jara",
}


def _tokens(t: str):
    return t.split()


def _extract_query(t: str, trigger_words: set, extra_fillers: set = frozenset()):
    """Agar tokens mein koi trigger word ho to usay aur baaki fillers ko
    hata kar jo bache us se query banata hai. Match na ho to None."""
    toks = _tokens(t)
    if not any(w in toks for w in trigger_words):
        return None
    fillers = _COMMON_VERB_FILLERS | trigger_words | extra_fillers
    remaining = [w for w in toks if w not in fillers]
    return " ".join(remaining).strip()


def contains_wake_word(text: str) -> bool:
    t = text.lower()
    return any(w in t for w in ["orta", "orda", "arta"])


def is_exit_command(text: str) -> bool:
    """Exit sirf tab true hota hai jab wake word AUR koi exit phrase dono
    isi utterance mein maujood hon (BUG FIX: pehle wake word ki zaroorat
    nahi thi, is liye "quit" jaisa aam lafz kahin bhi ORTA ko band kar
    sakta tha)."""
    t = text.lower()
    if not contains_wake_word(t):
        return False
    return any(p in t for p in EXIT_PHRASES)


def strip_wake_word(text: str) -> str:
    t = text
    for w in ["Orta", "orta", "ORTA", "Orda", "orda"]:
        t = t.replace(w, "")
    return t.strip(" ,.")


def handle_command(text: str):
    """
    PHASE 2: this is now a thin wrapper. It FIRST tries the new
    Intent Recognition Engine (intent_engine.py + tool_router.py), which
    understands many more phrasings (synonyms, typos, Urdu-English mixed
    input, and an LLM classifier fallback) and covers new tools
    (system info, OCR, media keys, browser automation, image previews,
    more Windows shortcuts, ...).

    If the new engine doesn't confidently match anything, we fall
    through to the ORIGINAL hand-written regex/keyword rules below
    (_legacy_handle_command) completely unchanged - so every command
    that worked before this phase still works exactly the same way.
    If neither matches, None is returned and the caller falls back to
    the Groq LLM chat, same as always.
    """
    # ---- Confirm / cancel a pending destructive action ALWAYS takes
    # priority over intent classification, so an in-progress "are you
    # sure?" flow (shutdown, restart, delete, recycle bin, ...) can never
    # get hijacked by the new engine matching something else first. ----
    t_check = text.lower().strip()
    if any(w in _tokens(t_check) for w in ["confirm", "haan", "yes", "confirmed"]):
        result = commands.confirm_pending_action()
        if result is not None:
            return result
    if any(w in _tokens(t_check) for w in ["cancel", "nahi", "no"]):
        if commands.cancel_pending_action():
            return "Theek hai, cancel kar diya, sir."

    match = intent_engine.classify(text)
    if match is not None:
        reply = tool_router.dispatch(match, memory=memory)
        if reply is not None:
            return reply
        # tool_router chose not to execute (e.g. missing entity) -
        # fall through to the legacy rules / LLM below.

    return _legacy_handle_command(text)


def _legacy_handle_command(text: str):
    """
    Original rule-based intent matching (unchanged from Phase 1). Agar
    koi built-in command match ho jaye to seedha result return karta
    hai. Warna None return karta hai taake caller Groq LLM se general
    jawab le sake.
    """
    t = text.lower().strip()

    # ---- Confirm / cancel a pending destructive action (shutdown/restart) ----
    if any(w in _tokens(t) for w in ["confirm", "haan", "yes", "confirmed"]):
        result = commands.confirm_pending_action()
        if result is not None:
            return result
        # koi pending action nahi tha, isay normal query ki tarah aage jaane do

    if any(w in _tokens(t) for w in ["cancel", "nahi", "no"]):
        if commands.cancel_pending_action():
            return "Theek hai, cancel kar diya, sir."

    # ---- YouTube ----
    if "youtube" in t:
        query = _extract_query(
            t, {"youtube"},
            {"khol", "kholo", "khool", "open", "search", "video", "per", "par", "pr", "pe"},
        )
        return commands.open_youtube(query or "")

    # ---- Shutdown ----
    if any(p in t for p in ["shutdown cancel", "shutdown rok", "cancel shutdown"]):
        return commands.cancel_shutdown()

    if any(p in t for p in ["pc off", "system off", "computer off", "pc band karo",
                             "computer band karo", "shutdown"]):
        # SECURITY FIX: ab turant shutdown nahi karta - pehle confirmation
        # maangta hai (dekhein commands.py mein pending-confirmation flow).
        return commands.request_shutdown_confirmation()

    if "restart" in t and any(w in t for w in ["pc", "system", "computer"]):
        return commands.request_restart_confirmation()

    # ---- Time / Date ----
    if any(w in t for w in ["time kiya", "time kya", "kitna time", "kya time", "waqt kiya", "waqt kya"]):
        return commands.get_time()
    if any(w in t for w in ["date kiya", "date kya", "aaj ki date", "aaj kya date"]):
        return commands.get_date()

    # ---- Screenshot ----
    if "screenshot" in t or "screen shot" in t:
        return commands.take_screenshot()

    # ---- Clipboard ----
    if "clipboard" in t and any(w in t for w in ["kya hai", "dikhao", "batao", "paste", "read"]):
        return commands.read_clipboard()
    m = re.search(r"clipboard\s+(?:mein|per|par)?\s*(.+?)\s+copy karo", t)
    if m:
        return commands.copy_to_clipboard(m.group(1).strip())

    # ---- Volume ----
    if "volume" in t or "awaz" in t:
        m = re.search(r"(\d{1,3})\s*(?:percent|pr|par|%)?", t)
        if any(w in t for w in ["mute"]):
            return commands.mute_volume(True)
        if any(w in t for w in ["unmute"]):
            return commands.mute_volume(False)
        if m and any(w in t for w in ["set", "kar do", "per set", "par set"]):
            return commands.set_volume(int(m.group(1)))
        if any(w in t for w in ["barhao", "barha do", "increase", "up", "tez"]):
            return commands.change_volume(10)
        if any(w in t for w in ["kam", "ghatao", "decrease", "down", "dheemi"]):
            return commands.change_volume(-10)
        if m:
            return commands.set_volume(int(m.group(1)))

    # ---- Brightness ----
    if "brightness" in t or "roshni" in t:
        m = re.search(r"(\d{1,3})\s*(?:percent|pr|par|%)?", t)
        if m and any(w in t for w in ["set", "kar do", "per set", "par set"]):
            return commands.set_brightness(int(m.group(1)))
        if any(w in t for w in ["barhao", "barha do", "increase", "up", "tez"]):
            return commands.change_brightness(10)
        if any(w in t for w in ["kam", "ghatao", "decrease", "down", "dheemi"]):
            return commands.change_brightness(-10)
        if m:
            return commands.set_brightness(int(m.group(1)))

    # ---- WiFi ----
    if "wifi" in t or "wi-fi" in t:
        if any(w in t for w in ["on", "chalao", "chala do", "enable"]):
            return commands.wifi_toggle(True)
        if any(w in t for w in ["off", "band", "disable"]):
            return commands.wifi_toggle(False)

    # ---- Bluetooth ----
    if "bluetooth" in t:
        if any(w in t for w in ["on", "chalao", "chala do", "enable"]):
            return commands.bluetooth_toggle(True)
        if any(w in t for w in ["off", "band", "disable"]):
            return commands.bluetooth_toggle(False)

    # ---- Lock / Sleep PC ----
    if "lock" in t and any(w in t for w in ["pc", "system", "computer"]):
        return commands.lock_pc()
    if "sleep" in t and any(w in t for w in ["pc", "system", "computer"]):
        return commands.sleep_pc()

    # ---- Recycle Bin ----
    if "recycle bin" in t and any(w in t for w in ["khali", "empty", "saaf"]):
        return commands.empty_recycle_bin()

    # ---- Battery ----
    if "battery" in t:
        return commands.battery_status()

    # ---- Google Maps (checked before images/search since "map" is specific) ----
    q = _extract_query(
        t, {"map", "maps", "location"},
        {"google", "googel", "gugal", "per", "par", "pe", "pr", "open", "khol", "kholo", "dikhao", "dikha"},
    )
    if q is not None:
        return commands.open_maps(q)

    # ---- Google Images ----
    q = _extract_query(
        t, {"image", "images", "imges", "photo", "photos", "pic", "pics", "tasveer", "tasveerein"},
        {"google", "googel", "gugal", "per", "par", "pe", "pr", "dikhao", "dikha", "khol", "kholo", "search"},
    )
    if q is not None:
        return commands.google_image_search(q)

    # ---- Google Search (general) ----
    if any(w in t for w in ["google", "googel", "gugal"]) and any(w in t for w in ["search", "dhoondo", "dhoond", "dhoondho"]):
        q = _extract_query(
            t, {"google", "googel", "gugal"},
            {"per", "par", "pe", "pr", "search", "dhoondo", "dhoond", "dhoondho", "karke", "batao"},
        )
        return commands.google_search(q or "")

    # ---- Close an app (checked before generic "open" rule) ----
    if any(w in _tokens(t) for w in ["band", "close"]) and not any(
        w in t for w in ["pc", "system", "computer", "shutdown", "wifi", "bluetooth", "recycle"]
    ):
        q = _extract_query(t, {"band", "close"}, set())
        if q:
            return commands.close_app(q)

    # ---- File / folder search ----
    m = re.search(r"(?:file|folder)\s+(?:dhoondo|dhoond do|search karo|dhoond)\s+(.+)", t)
    if m:
        return commands.search_files(m.group(1).strip())

    # ---- File / folder delete ----
    m = re.search(r"(.+?)\s+delete karo", t)
    if m:
        return commands.delete_path(m.group(1).strip())

    # ---- File / folder rename ----
    m = re.search(r"(.+?)\s+ka naam\s+(.+?)\s+kar do", t)
    if m:
        return commands.rename_path(m.group(1).strip(), m.group(2).strip())

    # ---- Who is X (supports both "X kon hai" and "who is X") ----
    m = re.match(r"^(.+?)\s+(?:kon hai|kaun hai|kon hay|kaun hay)\s*\??$", t)
    if not m:
        m = re.search(r"(?:kon hai|kaun hai|kon hay|kaun hay|who is)\s+(.+)", t)
    if m:
        name = m.group(1).strip(" ?")
        result = commands.who_is(name)
        if result:
            return result
        # agar wikipedia fail ho jaye to neeche LLM fallback chalega (None nahi return kiya tha yahan)

    # ---- Open website (e.g. "orta facebook.com khol do") ----
    m = re.search(r"([a-zA-Z0-9.-]+\.(?:com|org|net|pk|io|co))", t)
    if m and "youtube" not in t:
        return commands.open_website(m.group(1))

    # ---- Remember a fact ----
    m = re.search(r"yaad rakh(?:o|na|ein)\s+(?:ke\s+)?(.+)", t)
    if m:
        fact = m.group(1).strip()
        memory.remember_fact(f"note_{len(memory.all_facts()) + 1}", fact)
        return "Theek hai, mujhe yeh hamesha yaad rahega."

    # ---- Open a local app (supports "notepad khol do" AND "open notepad") ----
    if "." not in t:
        q = _extract_query(
            t, {"khol", "kholo", "khool", "open"},
            {"application", "app", "please"},
        )
        if q:
            return commands.open_local_app(q)

    return None  # koi rule match nahi hua -> Groq LLM se jawab lo


def process(user_text: str):
    user_text_clean = strip_wake_word(user_text)
    if not user_text_clean:
        speak("Jee, farmaiye.")
        return

    reply = handle_command(user_text_clean)
    if reply is None:
        history = memory.get_history_for_llm()
        try:
            # detailed=False: this is spoken aloud (voice mode), so keep it
            # short and natural instead of the long text-mode answers.
            reply = ask_groq(user_text_clean, history, memory.all_facts(), memory.get_summary(), detailed=False)
        except Exception as e:
            reply = f"Maazrat, Groq se jawab nahi mil saka: {e}"

    memory.add_message("user", user_text_clean)
    memory.add_message("assistant", reply)
    log.info("ORTA reply: %s", reply)
    speak(reply)


def main():
    if not GROQ_API_KEY:
        log.error("GROQ_API_KEY missing hai. '.env' file banayein aur is mein apni key daalein:")
        log.error("GROQ_API_KEY=your_key_here")
        sys.exit(1)

    speak(f"{ASSISTANT_NAME} online hai. Main aapki khidmat ke liye tayyar hoon, sir.")
    log.info("=== %s Assistant Running (Ctrl+C se rokein) ===", ASSISTANT_NAME)
    log.info("Bolein: 'Orta, ...' phir apna command ya sawaal.")

    while True:
        try:
            log.debug("sun raha hoon...")
            text = listen()
            if not text:
                continue
            log.info("Aapne kaha: %s", text)

            if is_exit_command(text):
                speak("Theek hai, main band ho raha hoon. Allah Hafiz.")
                break

            if contains_wake_word(text):
                process(text)
            # wake word ke bagair phrase ignore ho jaati hai (background noise se bachne ke liye)

        except KeyboardInterrupt:
            speak("Band ho raha hoon. Allah Hafiz.")
            break
        except Exception as e:
            log.exception("main loop error: %s", e)


if __name__ == "__main__":
    main()
