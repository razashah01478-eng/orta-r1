"""
ORTA GUI - Secondary pages

DashboardPage is fully real (uses psutil, already an ORTA dependency,
to show live CPU/RAM/Disk/Battery). The other pages (Settings, Memory,
Automation, Plugin Manager) are honest placeholders for the next build
milestones -- they say so explicitly rather than pretending to work.
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame,
    QProgressBar, QSizePolicy,
)

try:
    import psutil
except ImportError:  # pragma: no cover - psutil is in requirements.txt already
    psutil = None


class StatCard(QFrame):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("GlassPanel")
        self.setMinimumHeight(96)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("MetaLabel")
        layout.addWidget(self.title_label)

        self.value_label = QLabel("--")
        self.value_label.setStyleSheet("font-size: 20px; font-weight: 700;")
        layout.addWidget(self.value_label)

        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        layout.addWidget(self.bar)

    def set_value(self, text: str, percent: int = None):
        self.value_label.setText(text)
        if percent is not None:
            self.bar.setValue(max(0, min(100, int(percent))))
            self.bar.setVisible(True)
        else:
            self.bar.setVisible(False)


class DashboardPage(QWidget):
    """Live system stats. Refreshes every 2 seconds."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.cpu_card = StatCard("CPU")
        self.ram_card = StatCard("Memory")
        self.disk_card = StatCard("Disk")
        self.battery_card = StatCard("Battery")
        self.net_card = StatCard("Network (sent / recv)")
        self.provider_card = StatCard("Active AI Provider")

        grid.addWidget(self.cpu_card, 0, 0)
        grid.addWidget(self.ram_card, 0, 1)
        grid.addWidget(self.disk_card, 0, 2)
        grid.addWidget(self.battery_card, 1, 0)
        grid.addWidget(self.net_card, 1, 1)
        grid.addWidget(self.provider_card, 1, 2)
        root.addLayout(grid)

        note = QLabel(
            "GPU utilization and per-core temperature require optional "
            "platform-specific libraries and aren't wired up yet -- next milestone."
        )
        note.setObjectName("MetaLabel")
        note.setWordWrap(True)
        root.addWidget(note)
        root.addStretch()

        from config import GROQ_MODEL
        self.provider_card.set_value(f"Groq\n{GROQ_MODEL}")

        self._last_net = psutil.net_io_counters() if psutil else None

        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self._refresh)
        self.timer.start()
        self._refresh()

    def _refresh(self):
        if psutil is None:
            self.cpu_card.set_value("psutil not installed")
            return

        cpu = psutil.cpu_percent(interval=None)
        self.cpu_card.set_value(f"{cpu:.0f}%", percent=cpu)

        vm = psutil.virtual_memory()
        self.ram_card.set_value(f"{vm.used / (1024**3):.1f} / {vm.total / (1024**3):.1f} GB", percent=vm.percent)

        du = psutil.disk_usage("/")
        self.disk_card.set_value(f"{du.used / (1024**3):.0f} / {du.total / (1024**3):.0f} GB", percent=du.percent)

        battery = getattr(psutil, "sensors_battery", lambda: None)()
        if battery is not None:
            state = "Charging" if battery.power_plugged else "On battery"
            self.battery_card.set_value(f"{battery.percent:.0f}% · {state}", percent=battery.percent)
        else:
            self.battery_card.set_value("Not available")

        net = psutil.net_io_counters()
        if self._last_net is not None:
            sent_mb = (net.bytes_sent - self._last_net.bytes_sent) / 1024
            recv_mb = (net.bytes_recv - self._last_net.bytes_recv) / 1024
            self.net_card.set_value(f"{sent_mb:.0f} KB/s / {recv_mb:.0f} KB/s")
        self._last_net = net


class StubPage(QWidget):
    """Honest placeholder for a feature that isn't built yet -- explicitly
    says so and states which milestone it lands in, rather than showing
    dead buttons that pretend to work."""

    def __init__(self, title: str, blurb: str, milestone: str, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        heading = QLabel(title)
        heading.setObjectName("PageTitle")
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("StubCard")
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(10)
        card_layout.setAlignment(Qt.AlignTop)

        stub_title = QLabel(f"{title} is coming in {milestone}")
        stub_title.setObjectName("StubTitle")
        stub_title.setWordWrap(True)
        card_layout.addWidget(stub_title)

        body = QLabel(blurb)
        body.setObjectName("StubBody")
        body.setWordWrap(True)
        card_layout.addWidget(body)

        root.addWidget(card)
        root.addStretch()
