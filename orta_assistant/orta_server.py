"""
ORTA Assistant - Local API Server (Phase 1 of the ORTA R1 migration)
=====================================================================

This does NOT reimplement any assistant logic. It exposes the existing,
working Python backend (gui/backend.py's OrtaBackend, which itself
reuses main.handle_command, commands.py, intent_engine.py,
tool_router.py, memory.py and groq_client.py exactly as they are)
over a small local HTTP API, so the new Flutter UI can talk to it.

Run it with:

    pip install fastapi "uvicorn[standard]"
    python orta_server.py

By default it listens on http://127.0.0.1:8765 (localhost only - this
is NOT exposed to the network).

Endpoints
---------
GET  /api/health            -> {"status": "ok", "assistant_name": "Orta"}
GET  /api/history?limit=200 -> [{"role": "user"|"assistant", "content": str}, ...]
POST /api/chat              -> body {"message": str}      -> {"reply": str}
POST /api/confirm           -> confirms a pending destructive action (shutdown, delete, etc)
GET  /api/system            -> live CPU/RAM/disk/battery snapshot (system_info.py)
"""

from __future__ import annotations

import base64
import os
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from logger_setup import get_logger
from gui.backend import OrtaBackend
import commands

log = get_logger(__name__)

app = FastAPI(title="ORTA Local API", version="1.0.0")

# Folder holding the ChatGPT-style web UI (index.html, app.js, styles.css,
# manifest.json, service-worker.js, icons/). Built to run right alongside
# this server - open http://127.0.0.1:8765 in a browser to use it, or
# install it as a desktop PWA via the "Install app" button in the sidebar.
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")

# Flutter desktop/web dev builds call this from a different origin/port,
# so CORS is opened up - but the server itself only binds to localhost,
# so nothing outside this machine can reach it anyway.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

backend = OrtaBackend()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


class HistoryItem(BaseModel):
    role: str
    content: str


@app.get("/api/health")
def health():
    return {"status": "ok", "assistant_name": backend.assistant_name}


@app.get("/api/history", response_model=List[HistoryItem])
def history(limit: int = 200):
    return backend.recent_history(limit=limit)


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    message = (req.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message must not be empty")
    try:
        reply = backend.get_reply(message)
    except Exception as e:  # noqa: BLE001 - surface backend errors to the UI instead of a 500 page
        log.exception("chat handling failed")
        detail = f"{type(e).__name__}: {e}" if str(e) else f"{type(e).__name__} (see server terminal for the full traceback)"
        raise HTTPException(status_code=500, detail=detail) from e
    return ChatResponse(reply=reply)


_MAX_IMAGE_BYTES = 8 * 1024 * 1024  # 8 MB
_ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}


@app.post("/api/chat_image", response_model=ChatResponse)
async def chat_image(message: str = Form(""), image: UploadFile = File(...)):
    """Attach-an-image chat turn: 'message' is the optional caption/question,
    'image' is the uploaded file. Sends both to the vision-capable Groq
    model (see groq_client.ask_groq_vision) and returns its reply, exactly
    like /api/chat does for text-only turns."""
    if image.content_type not in _ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported image type: {image.content_type}")

    data = await image.read()
    if len(data) > _MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="Image too large (max 8 MB).")

    b64 = base64.b64encode(data).decode("ascii")
    data_url = f"data:{image.content_type};base64,{b64}"

    try:
        reply = backend.get_reply_for_image((message or "").strip(), data_url)
    except Exception as e:  # noqa: BLE001
        log.exception("chat_image handling failed")
        detail = f"{type(e).__name__}: {e}" if str(e) else f"{type(e).__name__} (see server terminal)"
        raise HTTPException(status_code=500, detail=detail) from e
    return ChatResponse(reply=reply)


@app.post("/api/confirm", response_model=ChatResponse)
def confirm():
    """Confirms whatever destructive action (shutdown, delete file,
    empty recycle bin, ...) is currently pending, exactly the same as
    saying/typing 'Orta, confirm' in the existing app."""
    reply = commands.confirm_pending_action()
    if reply is None:
        raise HTTPException(status_code=409, detail="No pending action to confirm")
    return ChatResponse(reply=reply)


@app.get("/api/system")
def system_snapshot():
    import system_info
    return system_info.get_snapshot()


@app.post("/api/new_chat", response_model=ChatResponse)
def new_chat():
    """Clears the persistent conversation memory so the web UI's
    'New chat' button starts a genuinely fresh context, exactly like
    typing 'forget everything' would via the existing memory.clear_all()."""
    backend.memory.clear_all()
    return ChatResponse(reply="ok")


# ---- Serve the web UI (must be registered AFTER the /api/* routes above,
# so those keep taking priority) ----
if os.path.isdir(WEB_DIR):
    app.mount("/icons", StaticFiles(directory=os.path.join(WEB_DIR, "icons")), name="icons")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(WEB_DIR, "index.html"))

    @app.get("/{filename}")
    def serve_web_file(filename: str):
        # Only ever serves known top-level web assets (app.js, styles.css,
        # manifest.json, service-worker.js) - never touches /api/* routes
        # since FastAPI matches those explicit paths first.
        path = os.path.join(WEB_DIR, filename)
        if os.path.isfile(path):
            return FileResponse(path)
        raise HTTPException(status_code=404, detail="Not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")
