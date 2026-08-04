"""
ORTA GUI - Background worker

Runs OrtaBackend.get_reply() off the UI thread so commands.py calls
(some of which hit the network, e.g. Groq / Wikipedia) never freeze
the interface.
"""

from PySide6.QtCore import QThread, Signal


class ChatWorker(QThread):
    reply_ready = Signal(str)
    error = Signal(str)

    def __init__(self, backend, user_text: str, parent=None):
        super().__init__(parent)
        self.backend = backend
        self.user_text = user_text

    def run(self):
        try:
            reply = self.backend.get_reply(self.user_text)
            self.reply_ready.emit(reply)
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))
