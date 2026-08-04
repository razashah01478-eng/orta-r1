# ORTA — Aapka JARVIS-Style AI Assistant 🤖

ORTA ek personal AI assistant hai (JARVIS se inspired), jo **Groq ki FREE API**
use karta hai, voice se command leta hai, PC control kar sakta hai, aur
har conversation ke baad **memory yaad rakhta hai** — kabhi bhoolta nahi.

---

## ✅ Features

- 🎙️ **Voice control** — bolein "Orta, ..." aur woh sun kar jawab dega
- 🧠 **Persistent memory** — restart ke baad bhi purani baatein yaad rehti hain (`memory_store.json`)
- 🧠✨ **Long-term memory (auto-summarization)** — jab conversation lambi ho jaati hai, purani baatein delete honay ki bajaye Groq se ek chhota summary ban kar hamesha ke liye save ho jaati hain (context window overload nahi hota, kuch bhoolta bhi nahi)
- 📺 **YouTube** — "Orta, YouTube per Coke Studio khol do"
- 💻 **PC power control** — "Orta, PC off kar do" / "restart karo" / "lock karo" / "sleep mode mein bhejo"
- 📁 **File/Folder control** — search, open, rename, delete (Recycle Bin mein, safe) — "Orta, file dhoondo resume", "Orta, test.txt delete karo"
- 🖥️ **App open/close** — "Orta, Chrome khol do" / "Orta, Chrome band karo"
- 🔊 **Volume control** — set/increase/decrease/mute — "Orta, volume 50 set karo" / "volume barha do" (Windows)
- 🔆 **Brightness control** — "Orta, brightness 70 par set karo" / "brightness kam karo"
- 📶 **WiFi & Bluetooth toggle** — "Orta, wifi off karo" / "bluetooth on karo"
- 📸 **Screenshot** — "Orta, screenshot le lo" (Pictures/ORTA_Screenshots mein save hota hai)
- 📋 **Clipboard control** — "Orta, clipboard mein ... copy karo" / "clipboard mein kya hai"
- 🔋 **Battery status** & 🗑️ **Recycle Bin khali karna** (Windows)
- 🔍 **"Kon hai" queries** — "Orta, Elon Musk kon hai?" (Wikipedia + Groq LLM fallback)
- 🌐 **Website kholna** — "Orta, facebook.com khol do"
- 💬 **Har kisam ka mashwara** — career, health, tech, personal advice — sab kuch Groq ke free LLM se
- 🗣️ **Deep, JARVIS-jaisi voice** — free Microsoft neural voice (edge-tts) se
- ⌨️ **Text mode bhi hai** — agar mic set up na ho to bhi test kar sakte hain (naye features bhi text mode mein kaam karte hain)
- 📝 **Detailed answers** — Web UI, text mode aur GUI mein Orta ab har sawal ka lamba, achi tarah organized (markdown ke sath) jawab deta hai. Voice mode ab bhi short/spoken-style rehta hai (bolne ke liye).
- 🖼️ **Image upload / vision** — Web chat mein 📎 attach button se koi bhi image/screenshot bhej kar us ke baare mein sawal poocho ("is image mein kya hai?", "is error ka matlab kya hai?"). Groq ke vision model se process hota hai.
- 🎨 **Naya advanced icon** — Sab PWA icon sizes (64–512) ek naye glowing "arc-reactor" style orb design se replace kar diye gaye hain (`web/icons/_generate_icon.py` se dobara generate/customize kiya ja sakta hai).
- 🧭 **Naye device-control features** — running processes ki list, process force-close, installed apps ki list, network info (local IP + Wi-Fi naam — **kabhi password nahi**), camera kholna, Explorer restart, dark mode on/off.

> ⚠️ **Security note**: Orta jaan-boojh kar koi bhi feature *nahi* rakhta jo saved passwords, browser-stored
> credentials, ya account login details khud-ba-khud nikal kar de — yeh malware jaisa risky behavior hoga.
> Apne saved passwords dekhne ke liye Chrome mein `chrome://password-manager/passwords` use karein.

> ⚠️ **Note**: Volume/Brightness/WiFi/Bluetooth/Recycle-Bin features zyada tar **Windows** ke liye
> best-effort implement kiye gaye hain (system tools jaise `pycaw`, `netsh`, PowerShell use karte hain).
> Mac/Linux par yeh commands graceful error message dengi bajaye crash karne ke. Kuch features
> (WiFi/Bluetooth toggle) ke liye Administrator rights bhi zaroori ho sakti hain.

> ⚠️ **Note on voice**: Movie wali asal JARVIS voice copyright-protected hai, isliye
> hoobahoo wahi awaz reproduce nahi ki ja sakti. Maine sab se qareeb free option
> (`en-GB-RyanNeural` — deep British male, thora pitch neeche kiya hua) diya hai.
> `.env` mein `EDGE_VOICE` change karke koi bhi doosri voice try kar sakte hain.

---

## 📦 Step 1: Project extract karein

Zip file extract karein, phir terminal/CMD mein us folder mein jayein:

```bash
cd orta_assistant
```

## 🔑 Step 2: FREE Groq API Key lein

1. https://console.groq.com/keys per jayein
2. Free account banayein (sirf email se, koi credit card nahi chahiye)
3. "Create API Key" per click karein aur key copy karein

## 🛠️ Step 3: Setup

```bash
# (Recommended) Virtual environment banayein
python -m venv venv

# Activate karein:
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Dependencies install karein
pip install -r requirements.txt
```

### ⚠️ PyAudio install mein masla aa raha ho (Windows)?

Agar `pip install pyaudio` fail ho, to yeh try karein:

```bash
pip install pipwin
pipwin install pyaudio
```

Ya phir [unofficial wheel](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) download karke install karein.

**Linux** per agar masla aaye:

```bash
sudo apt-get install portaudio19-dev python3-pyaudio
pip install pyaudio
```

## ⚙️ Step 4: `.env` file banayein

`.env.example` ko copy karke naam `.env` rakh dein, aur apni Groq key daal dein:

```bash
cp .env.example .env
```

Phir `.env` file open karke:

```
GROQ_API_KEY=gsk_yahan_apni_asal_key_dalein
```

## 🚀 Step 5: Chalayein!

**Voice mode** (mic aur speakers chahiye):

```bash
python main.py
```

**Text mode** (agar mic set up nahi hai, testing ke liye):

```bash
python text_mode.py
```

---

## 🗣️ Example Commands

| Aap kya bolein | ORTA kya karega |
|---|---|
| "Orta, PC off kar do" | 5 second mein system shutdown |
| "Orta, restart karo system" | System restart |
| "Orta, YouTube per Junoon ke gaane khol do" | YouTube search khulega |
| "Orta, Imran Khan kon hai" | Short summary batayega |
| "Orta, google.com khol do" | Browser mein website khulega |
| "Orta, yaad rakho ke meri birthday 10 August hai" | Fact hamesha ke liye save |
| "Orta, mujhe career advice chahiye software engineering mein" | Groq LLM se detailed mashwara |
| "Orta, Chrome khol do" / "Chrome band karo" | App open/close |
| "Orta, file dhoondo resume" | Desktop/Documents/Downloads mein search |
| "Orta, test.txt delete karo" | Recycle Bin mein bhejta hai (safe delete) |
| "Orta, old.txt ka naam new.txt kar do" | File/folder rename |
| "Orta, volume 60 set karo" / "volume barha do" / "mute karo" | Volume control |
| "Orta, brightness 40 par set karo" | Screen brightness |
| "Orta, wifi off karo" / "bluetooth on karo" | Network toggles |
| "Orta, screenshot le lo" | Screenshot save |
| "Orta, clipboard mein yeh copy karo" | Clipboard likhna |
| "Orta, pc lock karo" / "sleep karo" | Power state |
| "Orta, battery kitni hai" | Battery status |
| "Orta, exit" ya "band ho jao" | Assistant band ho jayega |

---

## 📁 Project Structure

```
orta_assistant/
├── main.py           # Voice mode - main loop, wake word "orta", intent routing
├── text_mode.py       # Text mode (bina mic ke test karne ke liye)
├── config.py           # Settings: naam, voice, Groq model, personality prompt
├── memory.py            # Persistent JSON-based memory (facts + history)
├── groq_client.py        # Groq LLM wrapper (free API)
├── voice.py                # Text-to-speech (edge-tts + offline fallback)
├── listen.py                 # Speech recognition (microphone se sunna)
├── commands.py                 # System commands: YouTube, shutdown, who-is, etc.
├── requirements.txt
├── .env.example
└── memory_store.json (auto-generated jab pehli dafa chalayein)
```

---

## 🔧 Customize karna

- **ORTA ka naam badalna ho** → `config.py` mein `ASSISTANT_NAME` change karein
- **Voice badalni ho** → `.env` mein `EDGE_VOICE` change karein (options ke liye terminal mein `edge-tts --list-voices` chalayein)
- **Personality badalni ho** → `config.py` mein `SYSTEM_PROMPT` edit karein
- **Naye commands add karne hon** → `commands.py` mein function likhein, phir `main.py` ke `handle_command()` mein rule add karein

---

## ❗ Troubleshooting

- **"GROQ_API_KEY missing"** → `.env` file check karein, key sahi se paste hui ho
- **Mic kaam nahi kar raha** → `text_mode.py` use karein testing ke liye
- **Awaz nahi aa rahi** → internet check karein (edge-tts ko internet chahiye); agar internet na ho to automatically offline `pyttsx3` voice per switch ho jayega
- **Shutdown command Mac/Linux per sudo maangta hai** → `commands.py` mein shutdown/restart functions ko root/sudo access chahiye ho sakta hai

---

---

## 🖥️ Phase 2: Desktop GUI (new)

ORTA now also has a professional PySide6 desktop app, built on top of
the exact same command router, memory, and Groq client as voice/text
mode -- nothing below was removed or replaced.

```bash
pip install -r requirements.txt   # now includes PySide6
python gui_app.py
```

What's real in this milestone:
- Full chat UI (markdown, copy button, typing-reveal animation, chat
  history restored from `memory_store.json` on launch)
- Dark/light theme toggle
- Sidebar navigation with animated page transitions
- Live Dashboard (CPU / RAM / Disk / Battery / Network via `psutil`)
- Every existing voice/text command still works when typed in chat
  (shutdown confirmation, volume, brightness, wifi/bluetooth, file
  search, "yaad rakho", who-is, YouTube, etc.)

What's an honest placeholder for now (says so on-screen, doesn't fake
functionality): Settings (multi-LLM provider switching, API keys),
Memory (semantic search/embeddings), Automation (routine builder),
Plugin Manager. These are the next build milestones.

`main.py` (voice) and `text_mode.py` (text) are untouched and still
run exactly as before -- the GUI is an additional entry point, not a
replacement.

---

## Phase 2: Intent Engine / True AI Agent

ORTA no longer relies purely on exact keyword matching. `handle_command()`
in `main.py` now tries a new **Intent Recognition Engine** first
(`intent_engine.py` + `tool_router.py`); if that doesn't confidently
match anything, it falls through to the original Phase 1 rules
unchanged, and if *those* also don't match, the Groq LLM chat fallback
kicks in exactly like before. Nothing that used to work has stopped
working - this only adds a smarter first attempt in front of it.

**How matching works (cheapest first):**
1. **Fuzzy/synonym matcher** (no network, no cost) - understands many
   different phrasings of the same request ("shutdown" / "turn off pc"
   / "switch off computer" / typos like "shutdwon"), in English, Roman
   Urdu, or mixed. Uses `rapidfuzz` for typo tolerance if installed.
2. **LLM intent classifier** (fallback) - if step 1 finds nothing, the
   utterance is sent to Groq with the list of available intents and
   asked to classify it as strict JSON. This is what lets ORTA
   understand looser phrasing like "I'm done for the day, shut it down"
   without every variant being hand-written.

**New commands/tools added this phase:**
- **Image search with inline previews**: "show me X images" / "download
  Y wallpaper" now downloads thumbnails and shows them directly in the
  GUI chat bubble (Markdown images), in addition to opening the full
  results page in your browser. (`image_search.py`)
- **System info**: "system info", "cpu usage", "how much ram", "gpu
  usage" -> CPU / RAM / disk / GPU / battery / OS snapshot.
  (`system_info.py`)
- **Internet check**: "am i online", "check internet".
- **Media keys**: "play/pause", "next song", "previous song" - controls
  whatever media player currently has focus. (`media_control.py`)
- **OCR**: "read text from image" / "ocr" - reads text out of the most
  recent ORTA screenshot (or a named image) via Tesseract.
  (`ocr_tool.py`)
- **More Windows shortcuts**: Task Manager, Control Panel, Settings,
  Device Manager, Registry Editor, CMD, PowerShell, File Explorer,
  Downloads/Documents/Desktop - all openable by name.
  (`commands.open_system_tool`)
- **Sign out**: "log out" / "sign out" (destructive, asks for
  confirmation first, same safety flow as shutdown/restart).
  (`commands.logout_user`)
- **Browser automation agent**: "new tab", "close tab", "go back/
  forward", "refresh page", "summarize this webpage" now drive a real,
  separate Playwright-controlled Chromium session rather than faking
  keyboard shortcuts. Quick "open a website" requests still just use
  your normal default browser as before. (`browser_agent.py`)

**Safety (unchanged principle, now generalized):** shutdown, restart,
delete, and empty-recycle-bin all still require you to say "Orta,
confirm" before anything destructive actually happens. This is now a
single, reusable confirmation mechanism in `commands.py`
(`request_confirmation` / `confirm_pending_action`) instead of being
hardcoded only for shutdown/restart, so any new destructive command
added in the future automatically gets the same protection.

**New optional dependencies** (see `requirements.txt` for the full,
already-updated list): `rapidfuzz`, `duckduckgo_search`, `requests`,
`pytesseract` + `Pillow` (+ the Tesseract binary), `gputil` (optional,
Nvidia GPU stats), `playwright` (run `playwright install chromium`
once after installing). Every new tool degrades to a clear, honest
"X isn't installed" message instead of crashing if a dependency is
missing - nothing was faked.

---

Banaya gaya ❤️ ke saath — Groq + Python se. Enjoy your ORTA! 🚀

---

## 🌐 New: Web App version (ChatGPT-style, installable)

Is repo mein ab ek `web/` folder bhi hai jo Orta ko ek **proper ChatGPT-jaisi website** ki tarah
serve karta hai — bilkul wahi backend (`commands.py`, `intent_engine.py`, `groq_client.py`,
`memory.py`) use karke, koi bhi feature remove kiye baghair.

### Run karna

```
pip install -r requirements.txt
python orta_server.py
```

Phir browser mein kholein: **http://127.0.0.1:8765**

Yeh ek FastAPI server hai jo:
- `/api/chat`, `/api/history`, `/api/confirm`, `/api/system`, `/api/new_chat` — asal assistant logic
- `/` aur baaki sab kuch — naya web UI (`web/index.html`, `web/app.js`, `web/styles.css`)

...same process mein serve karta hai — koi alag server chalane ki zaroorat nahi.

### PC pe app ki tarah "download/install" karna

Yeh ek **PWA (Progressive Web App)** hai. Chrome ya Edge mein `http://127.0.0.1:8765` khol kar:

1. Address bar ke sath ek **install icon** (⤓) dikhega, **ya**
2. Sidebar mein neeche "**Install app**" button dabayein.

Install karne ke baad Orta ek normal desktop app ki tarah Start Menu / Desktop / Taskbar mein
apne icon ke sath khulega — apni window mein, bina browser address bar ke.

### Features (sab kaam karte hain, exactly waisay hi jaisay text/voice mode mein):
- 💬 ChatGPT-jaisi dark theme, sidebar, **New chat** button, typing/streaming-style animation, Markdown + code rendering
- 🎙️ **Voice mode** — top-right mic icon se poora hands-free overlay (bolo → Orta sunta hai → jawab bolta hai), browser ki apni Speech Recognition/Synthesis use karta hai
- 🖥️ **Device control** — shutdown, restart, sign-out/logout, lock, sleep, volume, brightness, Wi-Fi, Bluetooth, screenshot, clipboard, recycle bin — sab `/api/chat` ke zariye asal command engine tak jaate hain
- ▶️ **YouTube kholna**, **Chrome/koi bhi app kholna**, **website kholna** — text/voice se boliye, wahi `open_youtube` / `open_local_app` / `open_website` chalta hai
- 🔎 **"Kon hai" / detail search** — kisi bhi cheez/insaan ke baray mein poochein, wahi Wikipedia+Groq fallback chalta hai
- ⚠️ Shutdown/restart jaisi destructive commands par UI mein ek **Confirm popup** aata hai (backend ki existing safety-confirmation ka hi UI wrapper)

### Zaroori note (important)

Ek **normal public/hosted website** browser ki security ki wajah se seedha aapka PC shutdown/lock
nahi kar sakti — is liye yeh web app **isi PC par local server (`orta_server.py`) ke saath** kaam
karti hai, bilkul us tarah jaise pehle Flutter app karti thi. Website sirf UI hai; asal device
control isi machine par chalne wale Python backend se hota hai — yeh architecture surakshit
(secure) aur zaroori dono hai.
