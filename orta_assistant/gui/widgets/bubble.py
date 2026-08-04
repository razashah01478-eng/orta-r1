"""
ORTA GUI - Chat bubble widget

A single message bubble (user or assistant). Assistant bubbles support
a "typing reveal" animation (text appears progressively) and a copy
button. Basic Markdown-ish formatting (```code blocks``` and *bold*)
is rendered via QTextEdit's Markdown support.
"""

from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QTextEdit, QPushButton,
    QSizePolicy, QApplication,
)


class ChatBubble(QFrame):
    def __init__(self, role: str, text: str, animate: bool = False, parent=None):
        super().__init__(parent)
        self.role = role
        self.full_text = text
        self._reveal_index = 0

        self.setObjectName("BubbleUser" if role == "user" else "BubbleAssistant")
        self.setMaximumWidth(560)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 10)
        outer.setSpacing(4)

        self.body = QTextEdit()
        self.body.setReadOnly(True)
        self.body.setFrameShape(QFrame.NoFrame)
        self.body.setStyleSheet("background: transparent; border: none;")
        self.body.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self.body.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.body.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.body.document().setDocumentMargin(0)
        self.body.document().contentsChanged.connect(self._resize_to_content)
        outer.addWidget(self.body)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        who = "You" if role == "user" else "ORTA"
        stamp = datetime.now().strftime("%H:%M")
        self.meta = QLabel(f"{who} · {stamp}")
        self.meta.setObjectName("MetaLabel")
        footer.addWidget(self.meta)
        footer.addStretch()

        if role == "assistant":
            copy_btn = QPushButton("Copy")
            copy_btn.setCursor(Qt.PointingHandCursor)
            copy_btn.setFlat(True)
            copy_btn.setStyleSheet(
                "QPushButton { color: inherit; font-size: 10px; border: none; }"
                "QPushButton:hover { text-decoration: underline; }"
            )
            copy_btn.clicked.connect(self._copy_text)
            footer.addWidget(copy_btn)

        outer.addLayout(footer)

        if animate:
            self.body.setMarkdown("")
            self._timer = QTimer(self)
            self._timer.setInterval(8)
            self._timer.timeout.connect(self._reveal_step)
            self._timer.start()
        else:
            self.body.setMarkdown(text)

    def _reveal_step(self):
        # Reveal a few characters at a time for a smooth, non-choppy feel.
        step = 3
        self._reveal_index = min(self._reveal_index + step, len(self.full_text))
        self.body.setMarkdown(self.full_text[: self._reveal_index])
        if self._reveal_index >= len(self.full_text):
            self._timer.stop()

    def _resize_to_content(self):
        doc_height = self.body.document().size().height()
        self.body.setFixedHeight(int(doc_height) + 8)

    def _copy_text(self):
        QApplication.clipboard().setText(self.full_text)
        self.meta.setText("Copied to clipboard")
        QTimer.singleShot(1500, lambda: self.meta.setText(
            f"{'You' if self.role == 'user' else 'ORTA'} · {datetime.now().strftime('%H:%M')}"
        ))


class BubbleRow(QFrame):
    """Wraps a ChatBubble so it aligns left (assistant) or right (user)."""

    def __init__(self, role: str, text: str, animate: bool = False, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        bubble = ChatBubble(role, text, animate=animate)
        if role == "user":
            layout.addStretch()
            layout.addWidget(bubble)
        else:
            layout.addWidget(bubble)
            layout.addStretch()
        self.bubble = bubble
