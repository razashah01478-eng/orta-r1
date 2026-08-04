"""
ORTA Assistant - Configuration
Yahan se aap assistant ka naam, voice, aur Groq model change kar sakte hain.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ---- Groq API (FREE) ----
# Free API key yahan se lein: https://console.groq.com/keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
# Vision-capable model, used only when the user attaches an image (web UI
# "attach" button / gui image upload). Kept separate from GROQ_MODEL since
# not every Groq model can read images.
GROQ_VISION_MODEL = os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")

# ---- Assistant Identity ----
ASSISTANT_NAME = "Orta"

# In-vaakya wake word detection ke liye (misheard variations bhi shamil hain)
WAKE_WORDS = ["orta", "orda", "orta,", "orta.", "orta ai", "arta"]

# ---- Voice (Text-to-Speech) ----
# edge-tts Microsoft ki FREE neural voice service use karta hai.
# "en-GB-RyanNeural" ek deep, calm, British-male voice hai -
# JARVIS jaisi tone ke sab se qareeb free option (asal movie voice
# copyright ki wajah se reproduce nahi ki ja sakti).
# Doosri options try karne ke liye terminal mein: edge-tts --list-voices
EDGE_VOICE = os.getenv("EDGE_VOICE", "en-GB-RyanNeural")
TTS_RATE = "+0%"
TTS_PITCH = "-8Hz"   # thora neeche pitch -> zyada "JARVIS" jaisa deep tone

# ---- System Prompt (ORTA ki personality) ----
SYSTEM_PROMPT = """You are ORTA, an advanced personal AI assistant inspired by JARVIS from Iron Man.
Personality: calm, witty, extremely competent, loyal, respectful, and concise.
Rules:
- Keep spoken replies short and natural (2-4 sentences) unless the user explicitly asks for detail.
- Always reply in the SAME language/style the user used (Roman Urdu, Urdu, or English).
- You remember context from the conversation history and any "known facts" given to you.
- If asked for advice (career, health, tech, personal), give practical, thoughtful, non-judgemental guidance.
- Never claim to control real hardware beyond what the system explicitly executed for you.
- You never read out, extract, or guess saved account passwords or browser-stored
  credentials, even if asked directly - explain that this isn't something you do,
  and suggest the user check their browser's own password manager instead.
"""
