"""
ORTA GUI - Sidebar navigation
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QButtonGroup

NAV_ITEMS = [
    ("chat", "💬  Chat"),
    ("dashboard", "📊  Dashboard"),
    ("memory", "🧠  Memory"),
    ("automation", "⚙️  Automation"),
    ("plugins", "🧩  Plugin Manager"),
    ("settings", "🛠️  Settings"),
]


class Sidebar(QWidget):
    page_selected = Signal(str)

    def __init__(self, assistant_name: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(4)

        title = QLabel(assistant_name.upper())
        title.setObjectName("SidebarTitle")
        layout.addWidget(title)

        subtitle = QLabel("Desktop Assistant")
        subtitle.setObjectName("SidebarSubtitle")
        layout.addWidget(subtitle)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)

        for key, label in NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked, k=key: self.page_selected.emit(k))
            self.group.addButton(btn)
            layout.addWidget(btn)

        layout.addStretch()

        self.group.buttons()[0].setChecked(True)
