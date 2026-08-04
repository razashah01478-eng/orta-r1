"""
ORTA GUI - Main window

Assembles: sidebar navigation, top bar (title + theme toggle), and a
QStackedWidget holding all pages. Page switches fade in/out. Chat is
fully functional; Dashboard shows live system stats; the rest are
clearly-labeled placeholders for upcoming milestones (see pages.py).
"""

from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QGraphicsOpacityEffect,
)

from gui import theme
from gui.sidebar import Sidebar
from gui.chat_page import ChatPage
from gui.pages import DashboardPage, StubPage
from gui.backend import OrtaBackend

PAGE_TITLES = {
    "chat": "Chat",
    "dashboard": "Dashboard",
    "memory": "Memory",
    "automation": "Automation",
    "plugins": "Plugin Manager",
    "settings": "Settings",
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.backend = OrtaBackend()
        self.current_theme = "dark"

        self.setWindowTitle(f"{self.backend.assistant_name} — AI Desktop Assistant")
        self.resize(1180, 760)
        self.setMinimumSize(960, 620)

        root_widget = QWidget()
        root_widget.setObjectName("AppRoot")
        self.setCentralWidget(root_widget)

        root_layout = QHBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = Sidebar(self.backend.assistant_name)
        self.sidebar.page_selected.connect(self.show_page)
        root_layout.addWidget(self.sidebar)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        # ---- top bar ----
        top_bar = QWidget()
        top_bar.setObjectName("TopBar")
        top_bar.setFixedHeight(56)
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(24, 0, 24, 0)

        self.crumb_label = QLabel("Chat")
        self.crumb_label.setStyleSheet("font-size: 13px; font-weight: 600;")
        top_bar_layout.addWidget(self.crumb_label)
        top_bar_layout.addStretch()

        self.theme_btn = QPushButton("☀")
        self.theme_btn.setObjectName("IconButton")
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.setFixedSize(32, 32)
        self.theme_btn.clicked.connect(self.toggle_theme)
        top_bar_layout.addWidget(self.theme_btn)

        right_col.addWidget(top_bar)

        # ---- stacked pages ----
        self.stack = QStackedWidget()
        right_col.addWidget(self.stack, stretch=1)

        self.pages = {}
        self._build_pages()

        right_widget = QWidget()
        right_widget.setLayout(right_col)
        root_layout.addWidget(right_widget, stretch=1)

        self.apply_theme("dark")
        self.show_page("chat")

    # ------------------------------------------------------------------
    def _build_pages(self):
        self.pages["chat"] = ChatPage(self.backend)
        self.pages["dashboard"] = DashboardPage()
        self.pages["memory"] = StubPage(
            "Memory",
            "Semantic search over everything ORTA remembers -- SQLite + "
            "embeddings, importance ranking, topic search, and one-click "
            "cleanup -- replacing the current flat JSON store.",
            "the next milestone",
        )
        self.pages["automation"] = StubPage(
            "Automation",
            "A visual builder for multi-step routines (e.g. \"every morning, "
            "check my battery, open my editor, and read me my reminders\"), "
            "built on top of the existing commands.py tool set.",
            "a later milestone",
        )
        self.pages["plugins"] = StubPage(
            "Plugin Manager",
            "Install, enable/disable, and hot-reload community tools with "
            "declared permissions -- built on top of the tool registry.",
            "a later milestone",
        )
        self.pages["settings"] = StubPage(
            "Settings",
            "Switch AI providers (OpenAI, Claude, Gemini, Ollama, LM Studio, "
            "OpenRouter, Groq), manage API keys securely, and configure voice, "
            "hotkeys, and privacy -- all from one page.",
            "the next milestone",
        )
        for page in self.pages.values():
            self.stack.addWidget(page)

    # ------------------------------------------------------------------
    def show_page(self, key: str):
        widget = self.pages.get(key)
        if widget is None:
            return
        self.crumb_label.setText(PAGE_TITLES.get(key, key.title()))
        self.stack.setCurrentWidget(widget)
        self._fade_in(widget)

    def _fade_in(self, widget: QWidget):
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(220)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start(QPropertyAnimation.DeleteWhenStopped)
        self._active_anim = anim  # keep a reference alive

    # ------------------------------------------------------------------
    def toggle_theme(self):
        self.apply_theme("light" if self.current_theme == "dark" else "dark")

    def apply_theme(self, name: str):
        self.current_theme = name
        _, stylesheet = theme.get(name)
        self.setStyleSheet(stylesheet)
        self.theme_btn.setText("🌙" if name == "dark" else "☀")
