"""
ORTA Assistant - Universal Tool Router (Phase 2)
==================================================

Takes an IntentMatch produced by intent_engine.classify() and actually
calls the right underlying function - commands.py, or one of the new
Phase 2 tool modules (image_search, system_info, media_control,
ocr_tool, browser_agent).

This is the ONLY place that needs to know how to turn "intent name +
entity text" into a real function call, so adding a brand new intent
never requires touching main.py, text_mode.py, or gui/backend.py again.

Destructive intents (confirm=True) are routed through commands.py's
generalized confirmation flow (request_confirmation / confirm_pending_action)
instead of being executed immediately - this reuses the exact same
pending-confirmation mechanism that already protects shutdown/restart.
"""

from __future__ import annotations

import importlib
from typing import Optional

from logger_setup import get_logger
from intent_engine import IntentMatch

log = get_logger(__name__)

_MODULE_CACHE = {}


def _resolve(dotted: str):
    """Resolves 'module.func' -> the actual callable, importing lazily so
    optional dependencies (Playwright, pytesseract, GPUtil...) are only
    ever imported if that specific feature is actually used."""
    module_name, func_name = dotted.split(".", 1)
    mod = _MODULE_CACHE.get(module_name)
    if mod is None:
        mod = importlib.import_module(module_name)
        _MODULE_CACHE[module_name] = mod
    return getattr(mod, func_name)


def dispatch(match: IntentMatch, memory=None) -> Optional[str]:
    """Executes the matched intent. Returns the reply string, or None if
    something about the match couldn't be executed (caller should then
    fall back to the legacy rule-based handler / LLM chat)."""
    intent = match.intent
    entity = match.entity

    # ---- special-cased intents that need the shared Memory instance ----
    if intent.handler == "memory_remember":
        if memory is None or not entity:
            return None
        memory.remember_fact(f"note_{len(memory.all_facts()) + 1}", entity)
        return "Theek hai, mujhe yeh hamesha yaad rahega."

    try:
        handler = _resolve(intent.handler)
    except Exception as e:
        log.warning("Could not resolve handler %s: %s", intent.handler, e)
        return None

    # ---- destructive actions go through confirmation first ----
    if intent.confirm and intent.handler not in (
        "commands.request_shutdown_confirmation",
        "commands.request_restart_confirmation",
    ):
        import commands
        prompt = intent.confirm_prompt.format(entity=entity) if intent.confirm_prompt else (
            f"Sir, kya aap waqai yeh action perform karna chahte hain? "
            f"Confirm karne ke liye 'Orta, confirm' boliye."
        )
        if intent.fixed_args:
            action = lambda: handler(*intent.fixed_args)
        elif intent.needs_entity:
            if not entity:
                return None  # nothing to act on - let legacy/LLM handle the ambiguity
            action = lambda: handler(entity)
        else:
            action = handler
        return commands.request_confirmation(intent.name, action, prompt)

    try:
        if intent.fixed_args:
            return handler(*intent.fixed_args)
        if intent.needs_entity:
            if not entity:
                # Some handlers (e.g. open_youtube, google_search) are fine
                # with an empty entity ("open youtube" -> just open the site).
                # Others (open_local_app, close_app, search_files) are not
                # useful with nothing to act on - let them fall through so
                # the legacy regex rules / LLM get a chance instead.
                if intent.name in {"youtube", "google_search", "google_image_search", "google_maps"}:
                    return handler(entity)
                return None
            return handler(entity)
        return handler()
    except TypeError as e:
        log.debug("Handler %s signature mismatch, trying no-arg call: %s", intent.handler, e)
        try:
            return handler()
        except Exception as e2:
            log.warning("Handler %s failed: %s", intent.handler, e2)
            return None
    except Exception as e:
        log.warning("Handler %s raised: %s", intent.handler, e)
        return f"Maazrat sir, is kaam mein masla aa gaya: {e}"
