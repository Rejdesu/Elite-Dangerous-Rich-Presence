import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence.app_state import AppState


class OverviewOptions(QWidget):
    """Display live application and Rich Presence status."""

    def __init__(self, state: AppState):
        super().__init__()

        self.state = state
        self.start_timestamp: int | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 16)
        layout.setSpacing(16)

        heading = QLabel("Overview")
        font = heading.font()
        font.setPointSize(20)
        font.setBold(True)
        heading.setFont(font)

        layout.addWidget(heading)
        layout.addWidget(
            QLabel("Application status and Rich Presence preview.")
        )

        # Application status
        status_group = QGroupBox("Application Status")
        status_layout = QFormLayout(status_group)

        self.discord_label = QLabel("Disconnected")
        self.game_label = QLabel("Not running")
        self.journal_label = QLabel("Inactive")
        self.event_label = QLabel("None")

        status_layout.addRow("Discord:", self.discord_label)
        status_layout.addRow("Elite Dangerous:", self.game_label)
        status_layout.addRow("Journal monitoring:", self.journal_label)
        status_layout.addRow("Latest event:", self.event_label)

        layout.addWidget(status_group)

        # Rich Presence preview
        preview_group = QGroupBox("Rich Presence Preview")
        preview_layout = QVBoxLayout(preview_group)

        self.empty_label = QLabel("No active Rich Presence")

        self.activity_widget = QWidget()
        activity_layout = QVBoxLayout(self.activity_widget)
        activity_layout.setContentsMargins(0, 0, 0, 0)
        activity_layout.setSpacing(4)

        self.activity_heading = QLabel("PLAYING A GAME")

        self.title_label = QLabel("Elite Dangerous")
        title_font = self.title_label.font()
        title_font.setPointSize(14)
        title_font.setBold(True)
        self.title_label.setFont(title_font)

        self.details_label = QLabel()
        self.state_label = QLabel()
        self.elapsed_label = QLabel()
        self.large_text_label = QLabel()
        self.asset_label = QLabel()

        for label in (
            self.details_label,
            self.state_label,
            self.elapsed_label,
            self.large_text_label,
            self.asset_label,
        ):
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)

        activity_layout.addWidget(self.activity_heading)
        activity_layout.addWidget(self.title_label)
        activity_layout.addWidget(self.details_label)
        activity_layout.addWidget(self.state_label)
        activity_layout.addWidget(self.elapsed_label)
        activity_layout.addWidget(self.large_text_label)
        activity_layout.addWidget(self.asset_label)

        # Custom button preview
        self.buttons_widget = QWidget()
        buttons_layout = QVBoxLayout(self.buttons_widget)
        buttons_layout.setContentsMargins(0, 8, 0, 0)
        buttons_layout.setSpacing(6)

        self.preview_buttons = []

        for _ in range(2):
            button = QPushButton()
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents
            )
            button.hide()

            self.preview_buttons.append(button)
            buttons_layout.addWidget(button)

        self.buttons_widget.hide()
        activity_layout.addWidget(self.buttons_widget)

        preview_layout.addWidget(self.empty_label)
        preview_layout.addWidget(self.activity_widget)

        layout.addWidget(preview_group)
        layout.addStretch()

        # Elapsed timer
        self.elapsed_timer = QTimer(self)
        self.elapsed_timer.setInterval(1000)
        self.elapsed_timer.timeout.connect(self.update_elapsed)

        # Connect state signals
        state.discord_changed.connect(self.update_discord)
        state.game_changed.connect(self.game_label.setText)
        state.journal_changed.connect(self.update_journal)
        state.event_changed.connect(self.event_label.setText)
        state.activity_changed.connect(self.update_activity)

        # Initialize current status
        self.update_discord(state.discord_connected)
        self.game_label.setText(state.game_status)
        self.update_journal(state.journal_monitoring)
        self.event_label.setText(state.latest_event or "None")
        self.update_activity(state.activity)

    def update_discord(self, connected: bool):
        self.discord_label.setText(
            "Connected" if connected else "Disconnected"
        )

    def update_journal(self, monitoring: bool):
        self.journal_label.setText(
            "Active" if monitoring else "Inactive"
        )

    def update_activity(self, activity: dict | None):
        active = activity is not None

        self.empty_label.setVisible(not active)
        self.activity_widget.setVisible(active)

        if not active:
            self.set_elapsed_start(None)
            self.update_buttons(None)
            return

        state_text = activity.get("state") or ""
        party_size = activity.get("party_size")

        if party_size and len(party_size) == 2:
            current, maximum = party_size
            count = f"({current} of {maximum})"
            state_text = f"{state_text} {count}".strip()

        fields = (
            (self.details_label, activity.get("details")),
            (self.state_label, state_text),
            (self.large_text_label, activity.get("large_text")),
        )

        for label, value in fields:
            label.setText(str(value) if value else "")
            label.setVisible(bool(value))

        asset = activity.get("large_image")

        self.asset_label.setText(
            f"Image asset: {asset}" if asset else ""
        )
        self.asset_label.setVisible(bool(asset))

        self.set_elapsed_start(activity.get("start"))
        self.update_buttons(activity.get("buttons"))

    def update_buttons(self, buttons):
        """Display enabled buttons from the activity payload."""

        buttons = buttons or []

        for index, widget in enumerate(self.preview_buttons):
            if index < len(buttons):
                label = buttons[index]["label"]
                widget.setText(label.replace("&", "&&"))
                widget.show()
            else:
                widget.setText("")
                widget.hide()

        self.buttons_widget.setVisible(bool(buttons))

    def set_elapsed_start(self, timestamp):
        try:
            self.start_timestamp = (
                int(timestamp) if timestamp is not None else None
            )
        except (TypeError, ValueError, OverflowError):
            self.start_timestamp = None

        if self.start_timestamp is None:
            self.elapsed_timer.stop()
            self.elapsed_label.clear()
            self.elapsed_label.hide()
            return

        self.elapsed_label.show()
        self.update_elapsed()

        if not self.elapsed_timer.isActive():
            self.elapsed_timer.start()

    def update_elapsed(self):
        if self.start_timestamp is None:
            return

        elapsed = max(
            0,
            int(time.time()) - self.start_timestamp,
        )

        hours, remainder = divmod(elapsed, 3600)
        minutes, seconds = divmod(remainder, 60)

        self.elapsed_label.setText(
            f"{hours:02d}:{minutes:02d}:{seconds:02d} elapsed"
        )