from PySide6.QtCore import (
    QEasingCurve,
    QRectF,
    QVariantAnimation,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QStatusBar,
    QWidget,
)

from elite_dangerous_rich_presence.app_state import AppState
from elite_dangerous_rich_presence.theme import COLORS


class StatusIndicator(QWidget):
    """Animated circular status indicator."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedSize(18, 18)

        self.color = QColor(COLORS["error"])
        self.pulse = 0.0

        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setDuration(1800)
        self.animation.setLoopCount(-1)
        self.animation.setEasingCurve(
            QEasingCurve.Type.InOutSine
        )
        self.animation.valueChanged.connect(
            self.update_pulse
        )

    def set_status(self, status):
        self.color = QColor(COLORS[status])
        self.update()

    def update_pulse(self, value):
        self.pulse = 1.0 - abs(2.0 * float(value) - 1.0)
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.animation.start()

    def hideEvent(self, event):
        self.animation.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )
        painter.setPen(QColor(0, 0, 0, 0))

        center = 9.0
        radius = 5.0 + 3.0 * self.pulse

        halo = QColor(self.color)
        halo.setAlphaF(0.12 + 0.16 * self.pulse)

        painter.setBrush(halo)
        painter.drawEllipse(
            QRectF(
                center - radius,
                center - radius,
                radius * 2,
                radius * 2,
            )
        )

        core = QColor(self.color)
        core.setAlphaF(0.75 + 0.25 * self.pulse)

        painter.setBrush(core)
        painter.drawEllipse(QRectF(5, 5, 8, 8))

        painter.end()


class StatusItem(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.indicator = StatusIndicator()
        self.label = QLabel()
        self.label.setObjectName("statusBarText")

        layout.addWidget(self.indicator)
        layout.addWidget(self.label)

    def set_status(self, text, status):
        self.label.setText(text)
        self.indicator.set_status(status)


class ApplicationStatusBar(QStatusBar):
    def __init__(self, state: AppState, parent=None):
        super().__init__(parent)

        self.setSizeGripEnabled(False)
        self.setMinimumHeight(34)
        self.setContentsMargins(12, 0, 12, 0)

        self.discord = StatusItem()
        self.game = StatusItem()

        self.addWidget(self.discord)
        self.addPermanentWidget(self.game)

        state.discord_changed.connect(
            self.update_discord
        )
        state.game_changed.connect(
            self.update_game
        )

        self.update_discord(state.discord_connected)
        self.update_game(state.game_status)

    def update_discord(self, connected):
        self.discord.set_status(
            "Discord: Connected"
            if connected
            else "Discord: Disconnected",
            "success" if connected else "error",
        )

    def update_game(self, status):
        colors = {
            "Running": "success",
            "Launcher open": "warning",
            "Not running": "error",
        }

        self.game.set_status(
            f"Elite Dangerous: {status}",
            colors.get(status, "warning"),
        )
