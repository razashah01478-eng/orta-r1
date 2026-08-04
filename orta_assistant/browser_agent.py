"""
ORTA Assistant - Playwright Browser Agent (Phase 2)

For real "browser control" (new tab, close tab, back, forward, refresh,
reading a page's content to summarize) ORTA drives its OWN automated
Chromium instance via Playwright, rather than trying to hack the
keyboard/OS-level browser the user already has open (which is fragile
and window-manager dependent). Quick "open this URL" style requests
still use the existing webbrowser.open() in commands.py.open_website(),
unchanged - this agent is only used for the explicit tab/navigation
control intents.

Requires: pip install playwright && playwright install chromium
"""

from __future__ import annotations

from logger_setup import get_logger

log = get_logger(__name__)

_state = {"playwright": None, "browser": None, "context": None, "page": None}


def _ensure_browser():
    if _state["page"] is not None:
        return _state["page"]

    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://www.google.com")

    _state.update(playwright=pw, browser=browser, context=context, page=page)
    return page


def _current_page():
    return _state["page"]


def new_tab(url: str = "") -> str:
    try:
        page = _ensure_browser()
        context = _state["context"]
        new_page = context.new_page()
        target = url.strip() or "https://www.google.com"
        if target and not target.startswith("http"):
            target = "https://" + target
        new_page.goto(target)
        _state["page"] = new_page
        return f"Naya tab khol diya, sir{f' ({url})' if url else ''}."
    except ImportError:
        return "'pip install playwright' aur 'playwright install chromium' zaroori hai."
    except Exception as e:
        return f"Naya tab nahi khol saka: {e}"


def close_tab() -> str:
    page = _current_page()
    if page is None:
        return "Filhaal koi automated browser tab open nahi hai, sir."
    try:
        pages = _state["context"].pages
        page.close()
        remaining = [p for p in pages if not p.is_closed()]
        _state["page"] = remaining[-1] if remaining else None
        return "Tab band kar diya, sir."
    except Exception as e:
        return f"Tab band nahi kar saka: {e}"


def go_back() -> str:
    page = _current_page()
    if page is None:
        return "Filhaal koi automated browser tab open nahi hai, sir."
    try:
        page.go_back()
        return "Peeche chala gaya, sir."
    except Exception as e:
        return f"Peeche nahi ja saka: {e}"


def go_forward() -> str:
    page = _current_page()
    if page is None:
        return "Filhaal koi automated browser tab open nahi hai, sir."
    try:
        page.go_forward()
        return "Aage chala gaya, sir."
    except Exception as e:
        return f"Aage nahi ja saka: {e}"


def refresh() -> str:
    page = _current_page()
    if page is None:
        return "Filhaal koi automated browser tab open nahi hai, sir."
    try:
        page.reload()
        return "Page refresh kar diya, sir."
    except Exception as e:
        return f"Refresh nahi kar saka: {e}"


def summarize_page(url_or_empty: str) -> str:
    """Fetches a page's visible text via Playwright and hands it to Groq
    for a short summary. Falls back to the currently open automated tab
    if no URL is given."""
    try:
        page = _ensure_browser()
        target = (url_or_empty or "").strip()
        if target:
            if not target.startswith("http"):
                target = "https://" + target
            page.goto(target)
        text = page.inner_text("body")[:6000]
    except ImportError:
        return "'pip install playwright' aur 'playwright install chromium' zaroori hai."
    except Exception as e:
        return f"Page load nahi kar saka: {e}"

    try:
        from groq_client import get_client
        from config import GROQ_MODEL
        client = get_client()
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "Summarize the following webpage content in 3-4 concise sentences."},
                {"role": "user", "content": text},
            ],
            temperature=0.3,
            max_tokens=300,
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        return f"Page load ho gaya lekin summarize nahi kar saka: {e}"
