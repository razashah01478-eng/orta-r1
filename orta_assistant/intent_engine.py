"""
ORTA Assistant - Intent Recognition Engine (Phase 2)
=====================================================

This module replaces rigid, single-shot keyword matching with a proper
Intent Recognition System while leaving every existing command in
commands.py / main.py completely untouched.

Design (two layers, cheapest-first):

  Layer 1 - Fast local matcher (no network, no API cost)
      - Normalizes the utterance (lowercase, punctuation strip).
      - Every INTENT has a set of "concept" synonym groups (English,
        Roman Urdu, and common misspellings all bucketed together).
      - Matching is fuzzy (rapidfuzz) so typos like "shutdwon",
        "yutube", "screnshot" still resolve correctly - falls back to
        plain substring matching if rapidfuzz isn't installed.
      - Once an intent's trigger concept is found, the remaining
        "filler" words (verbs like karo/do/please/open/kholo etc.) are
        stripped to obtain the entity/query text, the same way the
        original _extract_query() in main.py worked - just generalized
        across ALL intents instead of being re-written per command.

  Layer 2 - LLM intent classifier (fallback, only used if Layer 1 finds
      nothing). Sends the utterance plus the list of available intents
      to Groq and asks for strict JSON back: {"intent": "...", "entity":
      "..."}. This is what gives ORTA real natural-language flexibility
      ("switch off my computer", "I'm done for the day, shut it down")
      without needing to hand-enumerate every possible phrasing.

Both layers return an IntentMatch (or None). main.py's handle_command()
tries this engine FIRST; if it returns nothing, the original hand-written
regex/keyword rules in main.py still run exactly as before, and if THOSE
also return nothing, the Groq chat fallback in main.process() / gui/backend.py
still kicks in exactly as before. Nothing that used to work stops working -
this only adds a smarter first attempt in front of it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, Optional

from logger_setup import get_logger

log = get_logger(__name__)

try:
    from rapidfuzz import fuzz
    _HAS_RAPIDFUZZ = True
except ImportError:  # pragma: no cover - degrade gracefully if not installed
    _HAS_RAPIDFUZZ = False


# ----------------------------------------------------------------------
# Filler words stripped out of an utterance once an intent is detected,
# to leave behind just the "entity" (query / app name / file name / etc).
# Superset of the original main.py _COMMON_VERB_FILLERS, kept here so the
# original file doesn't need to change.
# ----------------------------------------------------------------------
FILLER_WORDS = {
    "karo", "kar", "kro", "do", "dijiye", "kijiye", "dena", "den", "dena",
    "please", "plz", "zara", "jara", "sir", "orta", "orda", "arta",
    "khol", "kholo", "khool", "open", "search", "dhoondo", "dhoond",
    "dhoondho", "batao", "dikhao", "dikha", "video", "per", "par", "pr",
    "pe", "the", "a", "an", "for", "me", "my", "on", "in", "at", "of",
}


def _normalize(text: str) -> str:
    t = text.lower().strip()
    t = re.sub(r"[^\w\s.:/\\-]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def _tokens(t: str):
    return t.split()


# Words where a fuzzy/typo match is NOT allowed, because two of them
# being "similar" almost always means OPPOSITE intents (e.g. "on" vs
# "off", "increase" vs "decrease"). Confusing these would be dangerous
# (e.g. turning wifi ON when the user asked to turn it OFF), so these
# always require an exact token match; every other word is fuzzy-matched
# for typo tolerance.
_STRICT_WORDS = {
    "on", "off", "up", "down", "increase", "decrease", "enable", "disable",
    "mute", "unmute", "open", "close", "next", "previous", "back", "forward",
    "in", "out",
}


def _word_matches(token: str, phrase_word: str, threshold: int = 87) -> bool:
    if token == phrase_word:
        return True
    if phrase_word in _STRICT_WORDS or token in _STRICT_WORDS:
        return False
    if not _HAS_RAPIDFUZZ:
        return False
    return fuzz.ratio(token, phrase_word) >= threshold


def _phrase_word_count(phrase_norm: str, text_tokens: list):
    """Returns (word_count, matched_phrase_words) if EVERY word of the
    phrase is present in the text (order-independent, typo-tolerant per
    word via _word_matches). Returns (0, []) if any word of the phrase
    has no match at all - a phrase only counts as matched in full."""
    phrase_words = phrase_norm.split()
    matched_words = []
    for pw in phrase_words:
        if any(_word_matches(tok, pw) for tok in text_tokens):
            matched_words.append(pw)
        else:
            return 0, []
    return len(phrase_words), matched_words


def extract_entity(text_tokens: list, matched_phrase_words: list, extra_fillers: set = frozenset()) -> str:
    """Removes tokens that correspond to the matched trigger phrase's
    words (fuzzy-matched, same logic used to detect the phrase) plus all
    known filler words, returning whatever tokens are left as the
    entity/query."""
    fillers = FILLER_WORDS | extra_fillers
    remaining = []
    for tok in text_tokens:
        if tok in fillers:
            continue
        if any(_word_matches(tok, pw) for pw in matched_phrase_words):
            continue
        remaining.append(tok)
    return " ".join(remaining).strip(" ,.-")


@dataclass
class Intent:
    name: str
    # Groups of synonymous trigger phrases (English + Roman Urdu + common
    # misspellings). ANY phrase from ANY inner list counts as a match.
    concepts: list  # list[list[str]]
    handler: str  # dotted reference resolved lazily by the router, e.g. "commands.take_screenshot"
    needs_entity: bool = True
    extra_fillers: set = field(default_factory=set)
    description: str = ""  # shown to the LLM classifier (Layer 2)
    confirm: bool = False  # potentially destructive -> require confirmation
    fixed_args: tuple = ()  # constant args passed instead of the extracted entity
    confirm_prompt: str = ""  # used only when confirm=True and handler isn't a request_* fn


@dataclass
class IntentMatch:
    intent: Intent
    entity: str
    source: str  # "fuzzy" or "llm"


# ----------------------------------------------------------------------
# INTENT TABLE
# Add new intents here - no other file needs to change for a new
# "understood phrase" to start working, only a new tool needs writing.
# ----------------------------------------------------------------------
INTENTS: list[Intent] = [
    Intent(
        name="shutdown",
        concepts=[["shutdown", "shut down", "power off", "poweroff", "turn off pc",
                   "turn off computer", "turn off my computer", "switch off computer",
                   "switch off pc", "close my computer", "pc off", "system off",
                   "computer off", "pc band", "computer band", "band kar do pc"]],
        handler="commands.request_shutdown_confirmation",
        needs_entity=False,
        description="Shut the computer down (destructive, needs confirmation).",
        confirm=True,
    ),
    Intent(
        name="restart",
        concepts=[["restart", "reboot", "restart pc", "restart computer", "restart system"]],
        handler="commands.request_restart_confirmation",
        needs_entity=False,
        description="Restart the computer (destructive, needs confirmation).",
        confirm=True,
    ),
    Intent(
        name="sleep",
        concepts=[["sleep pc", "sleep computer", "sleep system", "go to sleep",
                   "sleep mode"]],
        handler="commands.sleep_pc",
        needs_entity=False,
        description="Put the computer to sleep.",
    ),
    Intent(
        name="lock",
        concepts=[["lock pc", "lock computer", "lock system", "lock screen",
                   "lock my computer"]],
        handler="commands.lock_pc",
        needs_entity=False,
        description="Lock the computer screen.",
    ),
    Intent(
        name="logout",
        concepts=[["log out", "logout", "sign out", "signout"]],
        handler="commands.logout_user",
        needs_entity=False,
        description="Sign the current user out.",
        confirm=True,
        confirm_prompt="Sir, kya aap waqai sign out karna chahte hain? Confirm karne ke liye 'Orta, confirm' boliye.",
    ),
    Intent(
        name="mute",
        concepts=[["mute", "mute volume", "mute sound", "awaz band"]],
        handler="commands.mute_volume",
        needs_entity=False,
        fixed_args=(True,),
        description="Mute system volume.",
    ),
    Intent(
        name="unmute",
        concepts=[["unmute", "unmute volume", "awaz chalu"]],
        handler="commands.mute_volume",
        needs_entity=False,
        fixed_args=(False,),
        description="Unmute system volume.",
    ),
    Intent(
        name="youtube",
        concepts=[["youtube", "you tube", "yutube"]],
        handler="commands.open_youtube",
        extra_fillers={"youtube", "song", "songs", "music", "surah", "channel", "playlist", "shorts"},
        description="Search or play something on YouTube.",
    ),
    Intent(
        name="google_image_search",
        concepts=[["image", "images", "imges", "photo", "photos", "pic", "pics",
                   "wallpaper", "wallpapers", "tasveer", "tasveerein", "download image"]],
        handler="image_search.search_and_show",
        extra_fillers={"google", "download", "show", "me"},
        description="Search and display images of something (people, places, wallpapers).",
    ),
    Intent(
        name="google_maps",
        concepts=[["map", "maps", "location", "directions to", "nearby"]],
        handler="commands.open_maps",
        extra_fillers={"google", "show"},
        description="Open a location or directions on Google Maps.",
    ),
    Intent(
        name="google_search",
        concepts=[["google search", "search google", "google karo", "search for",
                   "find", "latest news", "search this"]],
        handler="commands.google_search",
        extra_fillers={"google", "on"},
        description="General web search on Google for information / news / facts.",
    ),
    Intent(
        name="wikipedia_who_is",
        concepts=[["who is", "kon hai", "kaun hai", "kon hay", "kaun hay", "what is"]],
        handler="commands.who_is",
        description="Look up who or what something/someone is (Wikipedia summary).",
    ),
    Intent(
        name="screenshot",
        concepts=[["screenshot", "screen shot", "screnshot", "capture screen"]],
        handler="commands.take_screenshot",
        needs_entity=False,
        description="Take a screenshot and save it.",
    ),
    Intent(
        name="ocr_read_image",
        concepts=[["read text from image", "read this image", "ocr", "extract text from image",
                   "read the screenshot", "text from picture"]],
        handler="ocr_tool.read_text_from_latest_image",
        needs_entity=False,
        description="Read/extract text from an image or the latest screenshot (OCR).",
    ),
    Intent(
        name="clipboard_read",
        concepts=[["clipboard", "what is on clipboard", "read clipboard", "paste"]],
        handler="commands.read_clipboard",
        needs_entity=False,
        description="Read what is currently on the clipboard.",
    ),
    Intent(
        name="volume_up",
        concepts=[["volume up", "increase volume", "barhao volume", "volume barha do",
                   "awaz barhao", "awaz tez"]],
        handler="commands.change_volume",
        needs_entity=False,
        fixed_args=(10,),
        description="Increase system volume.",
    ),
    Intent(
        name="volume_down",
        concepts=[["volume down", "decrease volume", "kam karo volume", "volume kam kar do",
                   "awaz kam", "awaz dheemi"]],
        handler="commands.change_volume",
        needs_entity=False,
        fixed_args=(-10,),
        description="Decrease system volume.",
    ),
    Intent(
        name="brightness_up",
        concepts=[["brightness up", "increase brightness", "roshni barhao"]],
        handler="commands.change_brightness",
        needs_entity=False,
        fixed_args=(10,),
        description="Increase screen brightness.",
    ),
    Intent(
        name="brightness_down",
        concepts=[["brightness down", "decrease brightness", "roshni kam"]],
        handler="commands.change_brightness",
        needs_entity=False,
        fixed_args=(-10,),
        description="Decrease screen brightness.",
    ),
    Intent(
        name="wifi_on",
        concepts=[["wifi on", "enable wifi", "wifi chalao", "turn on wifi"]],
        handler="commands.wifi_toggle",
        needs_entity=False,
        fixed_args=(True,),
        description="Turn WiFi on.",
    ),
    Intent(
        name="wifi_off",
        concepts=[["wifi off", "disable wifi", "wifi band karo", "turn off wifi"]],
        handler="commands.wifi_toggle",
        needs_entity=False,
        fixed_args=(False,),
        description="Turn WiFi off.",
    ),
    Intent(
        name="bluetooth_on",
        concepts=[["bluetooth on", "enable bluetooth", "bluetooth chalao"]],
        handler="commands.bluetooth_toggle",
        needs_entity=False,
        fixed_args=(True,),
        description="Turn Bluetooth on.",
    ),
    Intent(
        name="bluetooth_off",
        concepts=[["bluetooth off", "disable bluetooth", "bluetooth band karo"]],
        handler="commands.bluetooth_toggle",
        needs_entity=False,
        fixed_args=(False,),
        description="Turn Bluetooth off.",
    ),
    Intent(
        name="empty_recycle_bin",
        concepts=[["empty recycle bin", "recycle bin khali", "clear recycle bin",
                   "empty trash"]],
        handler="commands.empty_recycle_bin",
        needs_entity=False,
        description="Empty the Recycle Bin (destructive, needs confirmation).",
        confirm=True,
        confirm_prompt="Sir, kya aap waqai Recycle Bin khali karna chahte hain? Confirm karne ke liye 'Orta, confirm' boliye.",
    ),
    Intent(
        name="battery_status",
        concepts=[["battery", "battery status", "battery percentage", "how much battery"]],
        handler="commands.battery_status",
        needs_entity=False,
        description="Report battery percentage/charging state.",
    ),
    Intent(
        name="system_info",
        concepts=[["cpu usage", "ram usage", "memory usage", "disk space", "system info",
                   "system information", "gpu usage", "how much ram", "how much cpu",
                   "system stats", "system specs"]],
        handler="system_info.report",
        needs_entity=False,
        description="Report CPU / RAM / GPU / disk / temperature / internet status.",
    ),
    Intent(
        name="internet_status",
        concepts=[["internet working", "check internet", "am i online", "internet connection"]],
        handler="system_info.internet_status",
        needs_entity=False,
        description="Check whether the internet connection is working.",
    ),
    Intent(
        name="media_play_pause",
        concepts=[["play pause", "pause music", "play music", "resume music", "toggle play"]],
        handler="media_control.play_pause",
        needs_entity=False,
        description="Play/pause the current media.",
    ),
    Intent(
        name="media_next",
        concepts=[["next song", "next track", "skip song", "play next"]],
        handler="media_control.next_track",
        needs_entity=False,
        description="Skip to the next media track.",
    ),
    Intent(
        name="media_previous",
        concepts=[["previous song", "last song", "play previous", "go back song"]],
        handler="media_control.previous_track",
        needs_entity=False,
        description="Go to the previous media track.",
    ),
    Intent(
        name="open_system_tool",
        concepts=[[
            "task manager", "control panel", "settings", "device manager",
            "registry", "regedit", "command prompt", "cmd", "powershell",
            "file explorer", "explorer", "downloads folder", "documents folder",
            "desktop folder", "downloads", "documents", "desktop",
        ]],
        handler="commands.open_system_tool",
        needs_entity=False,
        description="Open a built-in Windows tool/folder (Task Manager, Control Panel, "
                     "Settings, Device Manager, Registry Editor, CMD, PowerShell, "
                     "File Explorer, Downloads, Documents, Desktop).",
    ),
    Intent(
        name="open_app",
        concepts=[["open", "launch", "start", "khol", "kholo", "khool"]],
        handler="commands.open_local_app",
        extra_fillers={"application", "app", "please"},
        description="Open/launch an installed application by name (chrome, spotify, "
                     "discord, vs code, notepad, calculator, whatsapp, telegram, steam, etc).",
    ),
    Intent(
        name="close_app",
        concepts=[["close", "band karo", "kill", "terminate", "quit app"]],
        handler="commands.close_app",
        description="Close/kill a running application by name.",
    ),
    Intent(
        name="search_files",
        concepts=[["find file", "search file", "find folder", "search folder",
                   "dhoondo file", "search my computer for", "find document",
                   "search for pdf"]],
        handler="commands.search_files",
        extra_fillers={"file", "folder", "files", "for"},
        description="Search for a file or folder by name on the computer.",
    ),
    Intent(
        name="open_path",
        concepts=[["open my project folder", "open folder", "open file"]],
        handler="commands.open_path",
        description="Open a specific file or folder by name.",
    ),
    Intent(
        name="delete_path",
        concepts=[["delete", "remove file", "delete file", "delete folder"]],
        handler="commands.delete_path",
        description="Delete (send to Recycle Bin) a file or folder by name (destructive).",
        confirm=True,
        confirm_prompt="Sir, kya aap waqai '{entity}' ko delete karna chahte hain? Confirm karne ke liye 'Orta, confirm' boliye.",
    ),
    Intent(
        name="browser_open",
        concepts=[["open website", "open site", "open url", "browse to"]],
        handler="commands.open_website",
        description="Open a specific website URL.",
    ),
    Intent(
        name="browser_new_tab",
        concepts=[["new tab", "open new tab"]],
        handler="browser_agent.new_tab",
        needs_entity=False,
        description="Open a new tab in the automated browser session.",
    ),
    Intent(
        name="browser_close_tab",
        concepts=[["close tab", "close this tab"]],
        handler="browser_agent.close_tab",
        needs_entity=False,
        description="Close the current tab in the automated browser session.",
    ),
    Intent(
        name="browser_back",
        concepts=[["go back", "browser back", "previous page"]],
        handler="browser_agent.go_back",
        needs_entity=False,
        description="Navigate the automated browser back a page.",
    ),
    Intent(
        name="browser_forward",
        concepts=[["go forward", "browser forward", "next page"]],
        handler="browser_agent.go_forward",
        needs_entity=False,
        description="Navigate the automated browser forward a page.",
    ),
    Intent(
        name="browser_refresh",
        concepts=[["refresh page", "reload page", "refresh tab"]],
        handler="browser_agent.refresh",
        needs_entity=False,
        description="Refresh the current page in the automated browser session.",
    ),
    Intent(
        name="summarize_webpage",
        concepts=[["summarize this webpage", "summarize this page", "summarize the page",
                   "summarize url"]],
        handler="browser_agent.summarize_page",
        description="Fetch a webpage's text and summarize it.",
    ),
    Intent(
        name="remember_fact",
        concepts=[["remember that", "yaad rakho", "yaad rakhna", "yaad rakhein", "note that"]],
        handler="memory_remember",
        description="Remember a fact the user wants stored for later.",
    ),

    # ---- New device-control intents ----
    Intent(
        name="list_processes",
        concepts=[["running processes", "list processes", "what programs are running",
                   "which apps are open", "task list", "process list"]],
        handler="commands.list_running_processes",
        needs_entity=False,
        description="List the currently running programs/processes and their RAM usage.",
    ),
    Intent(
        name="kill_process",
        concepts=[["force close", "force kill", "end task", "end process", "kill process"]],
        handler="commands.kill_process_by_name",
        description="Force-close a running program by name (destructive).",
        confirm=True,
        confirm_prompt="Sir, kya aap waqai '{entity}' ko force close karna chahte hain? Confirm karne ke liye 'Orta, confirm' boliye.",
    ),
    Intent(
        name="list_installed_apps",
        concepts=[["installed apps", "installed programs", "installed software",
                   "what apps are installed", "list of programs"]],
        handler="commands.list_installed_apps",
        needs_entity=False,
        description="List applications installed on this PC.",
    ),
    Intent(
        name="network_info",
        concepts=[["network info", "ip address", "my ip", "wifi name", "which wifi am i on",
                   "connected wifi", "network status"]],
        handler="commands.network_info",
        needs_entity=False,
        description="Report local IP address and connected Wi-Fi network name (never passwords).",
    ),
    Intent(
        name="open_camera",
        concepts=[["open camera", "camera khol", "launch camera"]],
        handler="commands.open_camera",
        needs_entity=False,
        description="Open the camera app.",
    ),
    Intent(
        name="restart_explorer",
        concepts=[["restart explorer", "fix taskbar", "explorer restart", "taskbar frozen"]],
        handler="commands.restart_explorer",
        needs_entity=False,
        description="Restart Windows Explorer (fixes a frozen taskbar/desktop).",
    ),
    Intent(
        name="dark_mode_on",
        concepts=[["dark mode on", "enable dark mode", "turn on dark mode", "dark theme on"]],
        handler="commands.toggle_dark_mode",
        needs_entity=False,
        fixed_args=(True,),
        description="Turn on Windows dark mode.",
    ),
    Intent(
        name="dark_mode_off",
        concepts=[["dark mode off", "disable dark mode", "turn off dark mode", "light mode on"]],
        handler="commands.toggle_dark_mode",
        needs_entity=False,
        fixed_args=(False,),
        description="Turn off Windows dark mode (light mode).",
    ),
]

_INTENTS_BY_NAME = {i.name: i for i in INTENTS}


def _match_layer1(text: str) -> Optional[IntentMatch]:
    norm = _normalize(text)
    text_toks = _tokens(norm)

    best: Optional[IntentMatch] = None
    best_score = 0
    for intent in INTENTS:
        for group in intent.concepts:
            for phrase in group:
                phrase_norm = _normalize(phrase)
                score, matched_words = _phrase_word_count(phrase_norm, text_toks)
                if score == 0:
                    continue
                # prefer the most specific (most words matched) phrase, so
                # e.g. "turn on wifi" (3 words, wifi_on) beats a shorter
                # incidental match, and antonym phrases like "turn off
                # wifi" simply never score (since "off" requires an exact
                # token match that isn't present).
                if score > best_score:
                    entity = ""
                    if intent.needs_entity:
                        entity = extract_entity(text_toks, matched_words, intent.extra_fillers)
                    best = IntentMatch(intent=intent, entity=entity, source="fuzzy")
                    best_score = score
    return best


_LLM_CLASSIFIER_SYSTEM_PROMPT = None  # built lazily, see below


def _build_llm_prompt() -> str:
    lines = [
        "You are an intent classifier for a desktop assistant called ORTA.",
        "Given the user's message, decide which ONE intent (if any) it matches.",
        "Respond with STRICT JSON only, no markdown, no explanation, in this exact shape:",
        '{"intent": "<intent_name or general_chat>", "entity": "<remaining query text or empty string>"}',
        "",
        "Available intents:",
    ]
    for intent in INTENTS:
        lines.append(f"- {intent.name}: {intent.description}")
    lines.append("- general_chat: anything else (normal conversation, opinions, advice, small talk).")
    return "\n".join(lines)


def _match_layer2_llm(text: str) -> Optional[IntentMatch]:
    """Fallback: ask the Groq LLM to classify intent when local fuzzy/synonym
    matching found nothing. Kept in its own try/except so any LLM/network
    failure just means we fall through to the existing chat pipeline,
    exactly like before this engine existed."""
    try:
        from groq_client import get_client
        from config import GROQ_MODEL
    except Exception:
        return None

    global _LLM_CLASSIFIER_SYSTEM_PROMPT
    if _LLM_CLASSIFIER_SYSTEM_PROMPT is None:
        _LLM_CLASSIFIER_SYSTEM_PROMPT = _build_llm_prompt()

    try:
        client = get_client()
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": _LLM_CLASSIFIER_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            temperature=0,
            max_tokens=120,
        )
        raw = completion.choices[0].message.content.strip()
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip()
        data = json.loads(raw)
        name = data.get("intent", "general_chat")
        if name == "general_chat" or name not in _INTENTS_BY_NAME:
            return None
        intent = _INTENTS_BY_NAME[name]
        entity = (data.get("entity") or "").strip()
        return IntentMatch(intent=intent, entity=entity, source="llm")
    except Exception as e:  # noqa: BLE001 - classifier is best-effort only
        log.debug("Intent LLM classifier failed/skipped: %s", e)
        return None


def classify(text: str, use_llm_fallback: bool = True) -> Optional[IntentMatch]:
    """Main entry point. Returns an IntentMatch or None (meaning: let the
    caller's existing rule-based/legacy pipeline handle it instead)."""
    if not text or not text.strip():
        return None

    match = _match_layer1(text)
    if match:
        if _looks_like_domain_misfire(match):
            # e.g. "facebook.com khol do" would otherwise match "open_app"
            # with entity "facebook.com" and try to launch it as a local
            # program. A bare domain/URL should always go through the
            # website opener instead - let it fall through to main.py's
            # existing domain regex (_legacy_handle_command), which
            # already handles this correctly.
            return None
        log.debug("Intent (fuzzy): %s entity=%r", match.intent.name, match.entity)
        return match

    if use_llm_fallback:
        match = _match_layer2_llm(text)
        if match:
            log.debug("Intent (llm): %s entity=%r", match.intent.name, match.entity)
            return match

    return None


_DOMAIN_RE = re.compile(r"^[a-zA-Z0-9.-]+\.(?:com|org|net|pk|io|co)(?:/.*)?$")


def _looks_like_domain_misfire(match: IntentMatch) -> bool:
    """True only when a generic 'open X' style intent (open_app/close_app)
    accidentally captured a bare domain/URL as its entity - those should
    always be opened as a website, not launched as a local program."""
    if match.intent.name not in {"open_app", "close_app"}:
        return False
    return bool(_DOMAIN_RE.match(match.entity.strip()))
