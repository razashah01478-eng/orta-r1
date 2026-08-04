"""
ORTA Assistant - Voice Input (Speech Recognition)
Microphone se aawaz sun kar text mein convert karta hai.
"""

import speech_recognition as sr

_recognizer = sr.Recognizer()
_recognizer.pause_threshold = 0.8
_recognizer.energy_threshold = 300
_recognizer.dynamic_energy_threshold = True


def listen(timeout: int = 6, phrase_time_limit: int = 10, language: str = "en-US"):
    """
    Mic se sunta hai aur recognized text return karta hai.
    Kuch na sunayi de ya samajh na aaye to None return karta hai.
    """
    try:
        with sr.Microphone() as source:
            _recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = _recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            except sr.WaitTimeoutError:
                return None
    except OSError as e:
        print(f"[listen] Microphone not found/available: {e}")
        return None

    try:
        # Google's free web speech API (via SpeechRecognition) - koi extra key nahi chahiye
        text = _recognizer.recognize_google(audio, language=language)
        return text
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"[listen] Speech recognition service error: {e}")
        return None
