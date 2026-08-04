"""
ORTA Assistant - Image Search Tool (Phase 2)

Searches for images (people, places, wallpapers, anything) and:
  - opens the full Google Images results page in the browser (existing
    behaviour from commands.google_image_search is preserved), AND
  - downloads a handful of thumbnails locally and returns a Markdown
    string with them embedded, so the GUI chat bubble (which already
    renders Markdown via QTextEdit.setMarkdown, see gui/widgets/bubble.py)
    shows real image previews inline instead of just a text link.

If there is no internet connection, or duckduckgo_search / requests
aren't installed, this degrades gracefully to the old text-only
behaviour - it NEVER hallucinates image URLs.
"""

from __future__ import annotations

import os
import re
import time
import urllib.parse

import commands  # reuse open_youtube-style browser open + existing wording
from logger_setup import get_logger

log = get_logger(__name__)

_CACHE_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "ORTA_ImageSearch")


def _safe_filename(query: str, idx: int, ext: str = "jpg") -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", query.lower()).strip("_")[:40] or "image"
    return f"{slug}_{idx}.{ext}"


def _download(url: str, dest_path: str, timeout: int = 8) -> bool:
    try:
        import requests
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            f.write(resp.content)
        return True
    except Exception as e:
        log.debug("Image download failed for %s: %s", url, e)
        return False


def search_and_show(query: str, max_images: int = 4) -> str:
    query = (query or "").strip()
    if not query:
        return "Kis cheez ki images dikhaoun, sir?"

    # Always open the full results page in the browser too (old behaviour).
    browser_msg = commands.google_image_search(query)

    try:
        from duckduckgo_search import DDGS
    except ImportError:
        return browser_msg + "\n\n(Inline previews ke liye 'pip install duckduckgo_search requests' zaroori hai.)"

    try:
        with DDGS() as ddgs:
            results = list(ddgs.images(query, max_results=max_images))
    except Exception as e:
        log.warning("Image search failed (no internet or blocked): %s", e)
        return browser_msg + f"\n\n(Inline preview download nahi ho saka - internet check karein: {e})"

    if not results:
        return browser_msg + "\n\n(Koi inline preview nahi mil saka.)"

    os.makedirs(_CACHE_DIR, exist_ok=True)
    lines = [f"**Images for '{query}':**", ""]
    saved_any = False
    for i, r in enumerate(results[:max_images], start=1):
        img_url = r.get("image") or r.get("thumbnail")
        source_url = r.get("url") or img_url
        if not img_url:
            continue
        ext = "jpg"
        m = re.search(r"\.(jpg|jpeg|png|webp|gif)(?:\?|$)", img_url, re.IGNORECASE)
        if m:
            ext = m.group(1).lower()
        dest = os.path.join(_CACHE_DIR, _safe_filename(query, i, ext))
        if _download(img_url, dest):
            saved_any = True
            local_url = "file:///" + dest.replace("\\", "/")
            lines.append(f"![{query} {i}]({local_url})")
            lines.append(f"[Open source]({source_url})")
            lines.append("")

    if not saved_any:
        return browser_msg + "\n\n(Thumbnails download nahi ho sakin, lekin browser mein results khol diye hain.)"

    lines.append(f"Poore results browser mein bhi khol diye hain, sir.")
    return "\n".join(lines)
