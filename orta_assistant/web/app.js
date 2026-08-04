/* Orta web frontend
   Talks to the existing local FastAPI server (orta_server.py) which
   wraps the real backend (commands.py / intent_engine.py / groq_client.py).
   This file does NOT reimplement any assistant logic — it only renders
   it as a ChatGPT-style UI, adds voice mode (browser Speech APIs) and
   makes the app installable as a PWA. */

const API_BASE = ""; // same origin as this page (served by orta_server.py)

const chatInner   = document.getElementById("chatInner");
const chatScroll  = document.getElementById("chatScroll");
const emptyState  = document.getElementById("emptyState");
const composer    = document.getElementById("composerInput");
const sendBtn     = document.getElementById("sendBtn");
const micBtn      = document.getElementById("micBtn");
const newChatBtn  = document.getElementById("newChatBtn");
const menuToggle  = document.getElementById("menuToggle");
const sidebar     = document.getElementById("sidebar");
const sidebarScrim= document.getElementById("sidebarScrim");
const connDot     = document.getElementById("connDot");
const connText    = document.getElementById("connText");
const installBtn  = document.getElementById("installBtn");
const voiceOverlay= document.getElementById("voiceOverlay");
const voiceOrb    = document.getElementById("voiceOrb");
const voiceStatus = document.getElementById("voiceStatus");
const voiceTranscript = document.getElementById("voiceTranscript");
const voiceCloseBtn = document.getElementById("voiceCloseBtn");
const voiceModeTopBtn = document.getElementById("voiceModeTopBtn");
const confirmToast = document.getElementById("confirmToast");
const confirmToastText = document.getElementById("confirmToastText");
const confirmYesBtn = document.getElementById("confirmYesBtn");
const confirmNoBtn  = document.getElementById("confirmNoBtn");
const attachBtn        = document.getElementById("attachBtn");
const attachInput      = document.getElementById("attachInput");
const attachPreview    = document.getElementById("attachPreview");
const attachPreviewImg = document.getElementById("attachPreviewImg");
const attachRemoveBtn  = document.getElementById("attachRemoveBtn");

marked.setOptions({ breaks: true, gfm: true });

let sending = false;
let attachedImageFile = null; // File object currently staged for the next message

/* ---------------- Utilities ---------------- */

function scrollToBottom(smooth = true) {
  chatScroll.scrollTo({ top: chatScroll.scrollHeight, behavior: smooth ? "smooth" : "auto" });
}

function renderMarkdown(text) {
  const raw = marked.parse(text || "");
  return DOMPurify.sanitize(raw);
}

function hideEmptyState() {
  if (emptyState) emptyState.style.display = "none";
}

function addMessage(role, text, { typing = false, imageUrl = null } = {}) {
  hideEmptyState();
  const row = document.createElement("div");
  row.className = `msg-row ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "You" : "O";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  if (typing) {
    bubble.innerHTML = `<div class="typing-dots"><span></span><span></span><span></span></div>`;
  } else {
    if (imageUrl) {
      const img = document.createElement("img");
      img.src = imageUrl;
      img.className = "msg-image";
      img.alt = "attached image";
      bubble.appendChild(img);
    }
    const textDiv = document.createElement("div");
    textDiv.innerHTML = renderMarkdown(text);
    bubble.appendChild(textDiv);
  }

  row.appendChild(avatar);
  row.appendChild(bubble);
  chatInner.appendChild(row);
  scrollToBottom();
  return bubble;
}

// Fake "typewriter" reveal for assistant replies (backend returns full text
// at once, but this keeps the ChatGPT-like streaming feel).
function typeIntoBubble(bubble, fullText) {
  return new Promise((resolve) => {
    let i = 0;
    const speed = fullText.length > 400 ? 2 : fullText.length > 150 ? 5 : 12;
    bubble.classList.add("cursor-blink");
    const step = () => {
      i += Math.max(1, Math.round(fullText.length / 220));
      const slice = fullText.slice(0, i);
      bubble.innerHTML = renderMarkdown(slice);
      scrollToBottom();
      if (i < fullText.length) {
        setTimeout(step, speed);
      } else {
        bubble.classList.remove("cursor-blink");
        bubble.innerHTML = renderMarkdown(fullText);
        resolve();
      }
    };
    step();
  });
}

/* ---------------- Backend calls ---------------- */

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (!res.ok) throw new Error("bad status");
    const data = await res.json();
    connDot.className = "dot ok";
    connText.textContent = `${data.assistant_name || "Orta"} · online`;
    return true;
  } catch (e) {
    connDot.className = "dot err";
    connText.textContent = "Local server not running";
    return false;
  }
}

async function loadHistory() {
  try {
    const res = await fetch(`${API_BASE}/api/history?limit=200`);
    if (!res.ok) return;
    const items = await res.json();
    if (!items || !items.length) return;
    hideEmptyState();
    for (const item of items) {
      addMessage(item.role === "user" ? "user" : "assistant", item.content);
    }
    scrollToBottom(false);
  } catch (e) { /* server offline, ignore */ }
}

function maybeShowConfirmToast(replyText) {
  if (!replyText) return;
  const needsConfirm = /orta,?\s*confirm/i.test(replyText) || /confirm karne/i.test(replyText);
  if (!needsConfirm) return;
  confirmToastText.textContent = "This action needs confirmation.";
  confirmToast.style.display = "flex";
}

confirmYesBtn.addEventListener("click", async () => {
  confirmToast.style.display = "none";
  const bubble = addMessage("assistant", "", { typing: true });
  try {
    const res = await fetch(`${API_BASE}/api/confirm`, { method: "POST" });
    const data = await res.json().catch(() => ({}));
    const reply = data.reply || (res.ok ? "Done." : "No pending action to confirm.");
    await typeIntoBubble(bubble, reply);
    speakIfVoiceMode(reply);
  } catch (e) {
    await typeIntoBubble(bubble, "Couldn't reach the local Orta server.");
  }
});
confirmNoBtn.addEventListener("click", () => {
  confirmToast.style.display = "none";
  sendMessage("cancel", { silent: false });
});

async function sendMessage(text, opts = {}) {
  text = (text || "").trim();
  const imageFile = attachedImageFile;
  if ((!text && !imageFile) || sending) return;
  sending = true;
  sendBtn.disabled = true;

  const imagePreviewUrl = imageFile ? URL.createObjectURL(imageFile) : null;
  addMessage("user", text, { imageUrl: imagePreviewUrl });
  composer.value = "";
  clearAttachment();
  autoResize();

  const bubble = addMessage("assistant", "", { typing: true });

  try {
    let res;
    if (imageFile) {
      const form = new FormData();
      form.append("message", text);
      form.append("image", imageFile);
      res = await fetch(`${API_BASE}/api/chat_image`, { method: "POST", body: form });
    } else {
      res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
    }
    let data = {};
    let rawText = "";
    try { rawText = await res.clone().text(); data = JSON.parse(rawText); } catch (e) { /* not JSON */ }
    if (!res.ok) {
      const shown = data.detail || rawText || `HTTP ${res.status}`;
      await typeIntoBubble(bubble, `⚠️ ${shown}`);
    } else {
      const reply = data.reply || "…";
      await typeIntoBubble(bubble, reply);
      maybeShowConfirmToast(reply);
      speakIfVoiceMode(reply);
    }
  } catch (e) {
    await typeIntoBubble(bubble, "⚠️ Can't reach the local Orta server. Make sure `python orta_server.py` is running on this PC.");
  } finally {
    sending = false;
    sendBtn.disabled = composer.value.trim().length === 0 && !attachedImageFile;
    checkHealth();
  }
}

/* ---------------- Image attach ---------------- */

function clearAttachment() {
  attachedImageFile = null;
  attachPreview.style.display = "none";
  attachPreviewImg.src = "";
  attachInput.value = "";
}

attachBtn.addEventListener("click", () => attachInput.click());

attachInput.addEventListener("change", () => {
  const file = attachInput.files && attachInput.files[0];
  if (!file) return;
  const allowed = ["image/png", "image/jpeg", "image/webp", "image/gif"];
  if (!allowed.includes(file.type)) {
    alert("Sirf PNG, JPEG, WEBP ya GIF images attach ki ja sakti hain.");
    attachInput.value = "";
    return;
  }
  if (file.size > 8 * 1024 * 1024) {
    alert("Image 8 MB se chhoti honi chahiye.");
    attachInput.value = "";
    return;
  }
  attachedImageFile = file;
  attachPreviewImg.src = URL.createObjectURL(file);
  attachPreview.style.display = "flex";
  sendBtn.disabled = composer.value.trim().length === 0 && !attachedImageFile;
});

attachRemoveBtn.addEventListener("click", () => {
  clearAttachment();
  sendBtn.disabled = composer.value.trim().length === 0;
});

/* ---------------- New chat ---------------- */

newChatBtn.addEventListener("click", async () => {
  chatInner.querySelectorAll(".msg-row").forEach((n) => n.remove());
  if (emptyState) emptyState.style.display = "";
  composer.value = "";
  autoResize();
  try {
    await fetch(`${API_BASE}/api/new_chat`, { method: "POST" });
  } catch (e) { /* older server without this route — fine, UI still clears */ }
});

/* ---------------- Composer ---------------- */

function autoResize() {
  composer.style.height = "auto";
  composer.style.height = Math.min(composer.scrollHeight, 180) + "px";
  sendBtn.disabled = composer.value.trim().length === 0 && !attachedImageFile;
}
composer.addEventListener("input", autoResize);
composer.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage(composer.value);
  }
});
sendBtn.addEventListener("click", () => sendMessage(composer.value));

document.querySelectorAll("[data-cmd]").forEach((btn) => {
  btn.addEventListener("click", () => sendMessage(btn.dataset.cmd));
});

/* ---------------- Sidebar (mobile) ---------------- */

menuToggle.addEventListener("click", () => sidebar.classList.toggle("open"));
sidebarScrim.addEventListener("click", () => sidebar.classList.remove("open"));

/* ---------------- Voice mode ---------------- */

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognizer = null;
let voiceModeActive = false;
let ttsEnabled = true;

function openVoiceOverlay() {
  voiceOverlay.classList.add("show");
  voiceModeActive = true;
  startListening();
}
function closeVoiceOverlay() {
  voiceOverlay.classList.remove("show");
  voiceModeActive = false;
  if (recognizer) { try { recognizer.stop(); } catch (e) {} }
  window.speechSynthesis.cancel();
}
voiceModeTopBtn.addEventListener("click", openVoiceOverlay);
voiceCloseBtn.addEventListener("click", closeVoiceOverlay);

function startListening() {
  if (!SpeechRecognition) {
    voiceStatus.textContent = "Voice input isn't supported in this browser. Try Chrome.";
    return;
  }
  recognizer = new SpeechRecognition();
  recognizer.lang = "ur-PK"; // Urdu/Roman-Urdu speech; falls back gracefully in most browsers
  recognizer.interimResults = true;
  recognizer.continuous = false;

  voiceOrb.className = "voice-orb listening";
  voiceStatus.textContent = "Listening…";
  voiceTranscript.textContent = "";

  recognizer.onresult = (event) => {
    let interim = "";
    let final = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const t = event.results[i][0].transcript;
      if (event.results[i].isFinal) final += t;
      else interim += t;
    }
    voiceTranscript.textContent = final || interim;
    if (final) {
      voiceStatus.textContent = "Thinking…";
      voiceOrb.className = "voice-orb";
      handleVoiceFinalText(final.trim());
    }
  };
  recognizer.onerror = () => {
    voiceStatus.textContent = "Didn't catch that — tap the mic to try again.";
    voiceOrb.className = "voice-orb";
  };
  recognizer.onend = () => {
    if (voiceModeActive && voiceOrb.className === "voice-orb listening") {
      // silence timeout, just stop cleanly
      voiceOrb.className = "voice-orb";
    }
  };
  try { recognizer.start(); } catch (e) {}
}

async function handleVoiceFinalText(text) {
  if (!text) { if (voiceModeActive) startListening(); return; }
  hideEmptyState();
  addMessage("user", text);
  const bubble = addMessage("assistant", "", { typing: true });
  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await res.json().catch(() => ({}));
    const reply = data.reply || "Sorry, I didn't get a reply.";
    bubble.innerHTML = renderMarkdown(reply);
    scrollToBottom();
    maybeShowConfirmToast(reply);
    speakInVoiceOverlay(reply);
  } catch (e) {
    const msg = "I can't reach the local Orta server right now.";
    bubble.innerHTML = renderMarkdown(msg);
    speakInVoiceOverlay(msg);
  }
}

function speakInVoiceOverlay(text) {
  if (!("speechSynthesis" in window)) {
    if (voiceModeActive) startListening();
    return;
  }
  const plain = text.replace(/[*_`#>-]/g, "");
  const utter = new SpeechSynthesisUtterance(plain);
  utter.rate = 1.0;
  voiceStatus.textContent = "Speaking…";
  voiceOrb.className = "voice-orb speaking";
  utter.onend = () => {
    if (voiceModeActive) {
      voiceOrb.className = "voice-orb";
      voiceTranscript.textContent = "";
      startListening();
    }
  };
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utter);
}

function speakIfVoiceMode(text) {
  if (!ttsEnabled || voiceModeActive) return; // voice overlay handles its own speaking
}

// Mic button in composer: quick one-shot dictation (not full voice mode)
micBtn.addEventListener("click", () => {
  if (!SpeechRecognition) {
    alert("Voice input isn't supported in this browser. Try Chrome or Edge.");
    return;
  }
  if (micBtn.classList.contains("recording")) {
    if (recognizer) try { recognizer.stop(); } catch (e) {}
    micBtn.classList.remove("recording");
    return;
  }
  const rec = new SpeechRecognition();
  rec.lang = "ur-PK";
  rec.interimResults = true;
  micBtn.classList.add("recording");
  rec.onresult = (event) => {
    let text = "";
    for (let i = 0; i < event.results.length; i++) text += event.results[i][0].transcript;
    composer.value = text;
    autoResize();
  };
  rec.onend = () => micBtn.classList.remove("recording");
  rec.onerror = () => micBtn.classList.remove("recording");
  recognizer = rec;
  try { rec.start(); } catch (e) {}
});

/* ---------------- PWA install ---------------- */

let deferredInstallPrompt = null;
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  installBtn.style.display = "flex";
});
installBtn.addEventListener("click", async () => {
  if (!deferredInstallPrompt) return;
  deferredInstallPrompt.prompt();
  await deferredInstallPrompt.userChoice;
  deferredInstallPrompt = null;
  installBtn.style.display = "none";
});
window.addEventListener("appinstalled", () => {
  installBtn.style.display = "none";
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("service-worker.js").catch(() => {});
  });
}

/* ---------------- Boot ---------------- */

(async function init() {
  await checkHealth();
  await loadHistory();
  setInterval(checkHealth, 15000);
  autoResize();
})();
