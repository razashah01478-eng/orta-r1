"""
ORTA GUI - Chat page

The main, fully working page: sends real messages through OrtaBackend
(commands.py rule-router + Groq LLM fallback + persistent memory),
same as text_mode.py / main.py, but with a proper chat UI:
markdown rendering, copy button, typing-reveal animation, streaming
"thinking" status pill, and Enter-to-send / Shift+Enter-for-newline.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QTextEdit,
    QPushButton, QLabel, QSizePolicy,
)

from gui.widgets.bubble import BubbleRow
from gui.chat_worker import ChatWorker


class ChatInputBox(QTextEdit):
    """A QTextEdit that sends on Enter and inserts a newline on Shift+Enter."""

    def __init__(self, on_send, parent=None):
        super().__init__(parent)
        self.on_send = on_send
        self.setObjectName("ChatInput")
        self.setPlaceholderText("Message ORTA... (Enter to send, Shift+Enter for a new line)")
        self.setFixedHeight(64)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (event.modifiers() & Qt.ShiftModifier):
            event.accept()
            self.on_send()
            return
        super().keyPressEvent(event)


class ChatPage(QWidget):
    def __init__(self, backend, parent=None):
        super().__init__(parent)
        self.backend = backend
        self.worker = None

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Chat")
        title.setObjectName("PageTitle")
        header.addWidget(title)
        header.addStretch()
        self.status_pill = QLabel("● Ready")
        self.status_pill.setObjectName("StatusPill")
        header.addWidget(self.status_pill)
        root.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("ChatScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.messages_container = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(4, 4, 4, 4)
        self.messages_layout.setSpacing(2)
        self.messages_layout.addStretch()
        self.scroll.setWidget(self.messages_container)
        root.addWidget(self.scroll, stretch=1)

        input_row = QHBoxLayout()
        input_row.setSpacing(10)
        self.input_box = ChatInputBox(self._send)
        input_row.addWidget(self.input_box, stretch=1)

        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("SendButton")
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.setFixedHeight(64)
        self.send_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.send_btn.setMinimumWidth(90)
        self.send_btn.clicked.connect(self._send)
        input_row.addWidget(self.send_btn)

        root.addLayout(input_row)

        self._load_history()

    # ---- history -----------------------------------------------------
    def _load_history(self):
        for turn in self.backend.recent_history(limit=100):
            self._add_bubble(turn["role"], turn["content"], animate=False)

    # ---- sending -------------------------------------------------------
    def _send(self):
        text = self.input_box.toPlainText().strip()
        if not text or self.worker is not None:
            return

        self.input_box.clear()
        self._add_bubble("user", text, animate=False)

        self.send_btn.setEnabled(False)
        self.status_pill.setText("● Thinking…")

        self.worker = ChatWorker(self.backend, text, parent=self)
        self.worker.reply_ready.connect(self._on_reply)
        self.worker.error.connect(self._on_error)
        self.worker.finished.connect(self._on_worker_done)
        self.worker.start()

    def _on_reply(self, reply: str):
        self._add_bubble("assistant", reply, animate=True)

    def _on_error(self, message: str):
        self._add_bubble("assistant", f"Something went wrong: {message}", animate=False)

    def _on_worker_done(self):
        self.send_btn.setEnabled(True)
        self.status_pill.setText("● Ready")
        self.worker = None

    # ---- helpers ---------------------------------------------------
    def _add_bubble(self, role: str, text: str, animate: bool):
        row = BubbleRow(role, text, animate=animate)
        # insert before the trailing stretch
        self.messages_layout.insertWidget(self.messages_layout.count() - 1, row)
        self._scroll_to_bottom()

    def _scroll_to_bottom(self):
        bar = self.scroll.verticalScrollBar()
        bar.rangeChanged.connect(lambda _min, mx: bar.setValue(mx))
