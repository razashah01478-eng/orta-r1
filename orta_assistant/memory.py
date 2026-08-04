"""
ORTA Assistant - Persistent Memory (with Long-Term Memory)
Conversation history aur "facts" (jo aap yaad rakhne ko kahain) JSON file
mein save hoti hain, isliye ORTA restart hone ke baad bhi kuch nahi bhoolta.

Long-term memory: jab raw conversation history bohot lambi ho jaati hai,
purani baatein permanently delete karne ki bajaye Groq LLM se ek chhota
"summary" bana kar save kar li jaati hain. Is tarah ORTA hafton/mahinon
purani baatein bhi (summarized form mein) yaad rakh sakta hai, bina
context window ko overload kiye.
"""

import json
import os
from datetime import datetime

MEMORY_FILE = os.path.join(os.path.dirname(__file__), "memory_store.json")


class Memory:
    def __init__(self, path: str = MEMORY_FILE, max_history: int = 20, summarize_after: int = 30):
        """
        max_history:      LLM ko bheji jaane wali raw recent messages ki tadaad
        summarize_after:  is se zyada messages jama hone par purani messages
                           summarize ho kar trim ho jaati hain
        """
        self.path = path
        self.max_history = max_history
        self.summarize_after = summarize_after
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    loaded.setdefault("facts", {})
                    loaded.setdefault("history", [])
                    loaded.setdefault("summary", "")
                    return loaded
            except Exception:
                pass
        return {"facts": {}, "history": [], "summary": ""}

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def add_message(self, role: str, content: str):
        self.data["history"].append(
            {"role": role, "content": content, "time": datetime.now().isoformat()}
        )
        self._summarize_if_needed()
        self.save()

    def _summarize_if_needed(self):
        """History bohot lambi ho jaye to purani messages ko ek chhote
        summary paragraph mein badal kar trim kar deta hai (long-term memory)."""
        history = self.data["history"]
        if len(history) <= self.summarize_after:
            return

        # Sab se purani messages jo trim honi hain (recent max_history chhod kar)
        old_messages = history[: len(history) - self.max_history]
        if not old_messages:
            return

        try:
            new_summary = self._call_summarizer(old_messages, self.data.get("summary", ""))
            self.data["summary"] = new_summary
            self.data["history"] = history[-self.max_history:]
        except Exception as e:
            # Agar Groq call fail ho jaye (internet/key issue) to data loss se
            # bachne ke liye hard cap laga dete hain taake file infinitely na barhe
            print(f"[memory] summarization fail hui ({e}), history hard-trim kar rahe hain")
            hard_cap = self.summarize_after * 3
            if len(history) > hard_cap:
                self.data["history"] = history[-hard_cap:]

    @staticmethod
    def _call_summarizer(old_messages, existing_summary: str) -> str:
        """Groq LLM se purani conversation ka chhota summary banwata hai."""
        from groq_client import get_client
        from config import GROQ_MODEL

        convo_text = "\n".join(f"{m['role']}: {m['content']}" for m in old_messages)
        prompt = (
            "Summarize the following older conversation between a user and their "
            "AI assistant ORTA into a short paragraph (max 6-8 sentences) capturing "
            "key facts, preferences, ongoing topics, and anything important to "
            "remember long-term. Merge it with the previous summary if given. "
            "Keep it factual and concise, no commentary.\n\n"
            f"Previous summary:\n{existing_summary or '(none yet)'}\n\n"
            f"New conversation to merge in:\n{convo_text}"
        )
        client = get_client()
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=400,
        )
        return completion.choices[0].message.content.strip()

    def get_history_for_llm(self):
        return [{"role": h["role"], "content": h["content"]} for h in self.data["history"]]

    def get_summary(self) -> str:
        """Long-term memory summary (purani, trim ho chuki conversations ka nichor)."""
        return self.data.get("summary", "")

    def remember_fact(self, key: str, value: str):
        self.data["facts"][key] = value
        self.save()

    def recall_fact(self, key: str):
        return self.data["facts"].get(key)

    def all_facts(self):
        return self.data["facts"]

    def clear_all(self):
        self.data = {"facts": {}, "history": [], "summary": ""}
        self.save()
