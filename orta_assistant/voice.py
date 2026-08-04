"""
ORTA Assistant - Voice Output (Text-to-Speech)
Primary: edge-tts (FREE Microsoft neural voices, natural JARVIS-like tone)
Fallback: pyttsx3 (fully offline, works even without internet)
"""

import asyncio
import os
import tempfile
import platform
import uuid


from config import EDGE_VOICE, TTS_RATE, TTS_PITCH


def speak(text: str):
    text = (text or "").strip()
    if not text:
        return
    print(f"[ORTA speaking]: {text}")
    try:
        asyncio.run(_speak_edge(text))
    except Exception as e:
        print(f"[voice] edge-tts unavailable ({e}) -> using offline voice fallback")
        _speak_offline(text)


async def _speak_edge(text: str):
    import edge_tts  # imported here so offline fallback still works if package missing

    communicate = edge_tts.Communicate(text, voice=EDGE_VOICE, rate=TTS_RATE, pitch=TTS_PITCH)
    # Har baar unique filename use karte hain (Windows par pichli file abhi bhi
    # kisi process/antivirus se "locked" ho sakti hai, jis se Permission denied
    # error aati hai agar hum hamesha wahi ek naam reuse karein).
    out_path = os.path.join(tempfile.gettempdir(), f"orta_speech_{uuid.uuid4().hex}.mp3")
    await communicate.save(out_path)
    try:
        _play_audio_blocking(out_path)
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass  # cleanup fail ho to bhi koi masla nahi


def _play_audio_blocking(path: str):
    try:
        from playsound import playsound
        playsound(path)
    except Exception as e:
        print(f"[voice] playsound failed ({e}), trying system player")
        system = platform.system()
        if system == "Windows":
            os.system(f'start /wait "" "{path}"')
        elif system == "Darwin":
            os.system(f'afplay "{path}"')
        else:
            os.system(f'mpg123 -q "{path}" 2>/dev/null || ffplay -nodisp -autoexit "{path}" -loglevel quiet')


def _speak_offline(text: str):
    """Fully offline fallback so ORTA always talks even without internet."""
    import pyttsx3

    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    for v in engine.getProperty("voices"):
        name = v.name.lower()
        if "male" in name or "david" in name or "ryan" in name:
            engine.setProperty("voice", v.id)
            break
    engine.say(text)
    engine.runAndWait()
