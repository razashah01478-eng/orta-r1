"""
ORTA Assistant - Groq LLM Client
Groq ka free, super-fast inference API use karta hai (llama-3.3-70b-versatile).
"""

from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, GROQ_VISION_MODEL, SYSTEM_PROMPT

_client = None

# Appended on top of the base SYSTEM_PROMPT for text-based surfaces (web
# chat UI, text mode, GUI). Voice mode keeps the original short/spoken
# style, since long answers are awkward to listen to out loud.
_DETAILED_ADDENDUM = """
For this text conversation (not spoken aloud): give thorough, detailed,
well-organized answers instead of short ones. Explain reasoning, add
relevant context/examples, and use markdown (headings, bullet points,
code blocks) where it helps readability. Only keep a reply short if the
user explicitly asks for something brief/one-line.
"""


def get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


def _build_messages(user_text: str, history: list, facts: dict, summary: str, detailed: bool):
    system_prompt = SYSTEM_PROMPT + (_DETAILED_ADDENDUM if detailed else "")
    messages = [{"role": "system", "content": system_prompt}]

    if summary:
        messages.append(
            {"role": "system", "content": f"Long-term memory (summary of older conversations):\n{summary}"}
        )

    if facts:
        facts_str = "\n".join(f"- {k}: {v}" for k, v in facts.items())
        messages.append(
            {"role": "system", "content": f"Known facts to remember about the user:\n{facts_str}"}
        )

    messages.extend(history)
    messages.append({"role": "user", "content": user_text})
    return messages


def ask_groq(user_text: str, history: list, facts: dict, summary: str = "", detailed: bool = True) -> str:
    """
    user_text: current user message
    history:   list of {"role": "user"/"assistant", "content": str} from memory (recent messages)
    facts:     dict of remembered facts about the user
    summary:   long-term memory summary of older conversations (optional)
    detailed:  True (default) for text surfaces (web UI/text mode/GUI) - gives
               long, thorough answers. Voice mode (main.py) passes False so
               spoken replies stay short and natural.
    """
    client = get_client()
    messages = _build_messages(user_text, history, facts, summary, detailed)

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.6,
        max_tokens=500 if not detailed else 2000,
    )
    return completion.choices[0].message.content.strip()


def ask_groq_vision(user_text: str, image_data_url: str, history: list, facts: dict, summary: str = "") -> str:
    """
    Same as ask_groq, but attaches an image (data URL: "data:image/png;base64,...")
    to the user's message so a vision-capable Groq model can look at it -
    used when the user attaches a photo/screenshot/file in the web chat UI.
    """
    client = get_client()
    messages = _build_messages(user_text or "Is image mein kya hai? Tafseel se batao.",
                                history, facts, summary, detailed=True)

    # Replace the plain-text last user message with a multimodal one
    # (text + image) - the format Groq's vision models expect.
    messages[-1] = {
        "role": "user",
        "content": [
            {"type": "text", "text": user_text or "Is image mein kya hai? Tafseel se batao."},
            {"type": "image_url", "image_url": {"url": image_data_url}},
        ],
    }

    completion = client.chat.completions.create(
        model=GROQ_VISION_MODEL,
        messages=messages,
        temperature=0.6,
        max_tokens=2000,
    )
    return completion.choices[0].message.content.strip()
