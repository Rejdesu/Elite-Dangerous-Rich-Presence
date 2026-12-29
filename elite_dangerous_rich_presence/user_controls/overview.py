import time
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLayout,
    QScrollArea,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence.app_state import AppState
from elite_dangerous_rich_presence.linux_launcher import launch_elite_dangerous
from elite_dangerous_rich_presence.linux_processes import any_active
from elite_dangerous_rich_presence.event_processor import ASSET_BASE_URL
from elite_dangerous_rich_presence.widgets import (
    PageHeader,
    SectionCard,
    SecondaryText,
)

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"



class OverviewOptions(QWidget):
    """Display live application and Rich Presence status."""

    def __init__(self, state: AppState):
        super().__init__()

        self.state = state
        self.start_timestamp: int | None = None

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(12)
        layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinimumSize
        )

        layout.addWidget(
            PageHeader(
                "Overview",
                "Monitor your game activity and Discord Rich Presence.",
            )
        )
        layout.addSpacing(4)

        # Rich Presence preview
        preview_group = SectionCard("Rich Presence Preview")

        self.empty_label = SecondaryText(
            "No active Rich Presence"
        )
        self.empty_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.empty_label.setMinimumHeight(100)

        self.activity_widget = QFrame()
        self.activity_widget.setObjectName("presencePreview")

        activity_layout = QVBoxLayout(self.activity_widget)
        activity_layout.setContentsMargins(16, 16, 16, 16)
        activity_layout.setSpacing(12)

        self.activity_heading = QLabel("PLAYING A GAME")
        self.activity_heading.setObjectName("previewHeading")

        activity_layout.addWidget(self.activity_heading)

        presence_layout = QHBoxLayout()
        presence_layout.setSpacing(16)
        presence_layout.setAlignment(
            Qt.AlignmentFlag.AlignTop
        )

        self.asset_label = QLabel()
        self.asset_label.setFixedSize(104, 104)
        self.asset_label.setObjectName("previewArtwork")
        self.asset_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.current_asset = None

        presence_layout.addWidget(
            self.asset_label,
            0,
            Qt.AlignmentFlag.AlignTop,
        )

        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)

        self.title_label = QLabel("Elite Dangerous")
        self.title_label.setObjectName("previewTitle")

        self.details_label = QLabel()
        self.state_label = QLabel()
        self.elapsed_label = QLabel()
        self.large_text_label = QLabel()

        self.elapsed_label.setObjectName("previewElapsed")
        self.large_text_label.setObjectName("secondaryText")

        for label in (
            self.title_label,
            self.details_label,
            self.state_label,
            self.elapsed_label,
            self.large_text_label,
        ):
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            text_layout.addWidget(label)

        text_layout.addStretch()

        presence_layout.addLayout(text_layout, 1)
        activity_layout.addLayout(presence_layout)

        # Custom button preview
        self.buttons_widget = QWidget()
        buttons_layout = QVBoxLayout(self.buttons_widget)
        buttons_layout.setContentsMargins(0, 4, 0, 0)
        buttons_layout.setSpacing(6)

        self.preview_buttons = []

        for _ in range(2):
            button = QPushButton()
            button.setObjectName("previewButton")
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents
            )
            button.hide()

            self.preview_buttons.append(button)
            buttons_layout.addWidget(button)

        self.buttons_widget.hide()
        activity_layout.addWidget(self.buttons_widget)

        preview_group.addWidget(self.empty_label)
        preview_group.addWidget(self.activity_widget)
        preview_group.addWidget(
            SecondaryText(
                "Live preview of your current Discord activity."
            )
        )

        layout.addWidget(preview_group)

        # Journal monitoring
        journal_card = SectionCard("Journal Monitoring")

        journal_layout = QFormLayout()
        journal_layout.setContentsMargins(0, 0, 0, 0)
        journal_layout.setSpacing(10)

        self.journal_label = QLabel()
        self.event_label = SecondaryText("None")
        self.event_label.setTextFormat(Qt.TextFormat.PlainText)

        journal_layout.addRow(
            "Monitoring status:", self.journal_label
        )
        journal_layout.addRow(
            "Latest event:", self.event_label
        )

        journal_card.addLayout(journal_layout)

        layout.addWidget(journal_card)

        # Quick Launch
        launch_card = SectionCard("Quick Launch")

        launch_card.addWidget(
            SecondaryText(
                "Launch Elite Dangerous using your configured launch method."
            )
        )

        self.launch_button = QPushButton("Launch Elite Dangerous")
        self.launch_button.setObjectName("primaryButton")
        self.launch_button.clicked.connect(self.launch_game)

        launch_card.addWidget(self.launch_button)

        layout.addWidget(launch_card)
        layout.addStretch()

        scroll.setWidget(page)
        outer_layout.addWidget(scroll)

        # Elapsed timer
        self.elapsed_timer = QTimer(self)
        self.elapsed_timer.setInterval(1000)
        self.elapsed_timer.timeout.connect(self.update_elapsed)

        # Connect state signals
        state.journal_changed.connect(self.update_journal)
        state.game_changed.connect(self.update_launch_button)
        state.event_changed.connect(self.event_label.setText)
        state.activity_changed.connect(self.update_activity)

        # Initialize current status
        self.update_journal(state.journal_monitoring)
        self.update_launch_button(state.game_status)
        self.event_label.setText(state.latest_event or "None")
        self.update_activity(state.activity)

    @staticmethod
    def set_status(label, text, status):
        label.setText(text)
        label.setProperty("status", status)

        label.style().unpolish(label)
        label.style().polish(label)
        label.update()

    def update_launch_button(self, status: str):
        labels = {
            "Running": "Elite Dangerous is running",
            "Launcher open": "Launcher already open",
            "Not running": "Launch Elite Dangerous",
        }

        self.launch_button.setText(
            labels.get(status, "Launch unavailable")
        )
        self.launch_button.setEnabled(
            status == "Not running"
        )

    def launch_game(self):
        if any_active():
            QMessageBox.information(
                self,
                "Elite Dangerous",
                "Elite Dangerous or its launcher is already running.",
            )
            return

        try:
            launch_elite_dangerous()

        except (RuntimeError, ValueError, OSError) as error:
            QMessageBox.warning(
                self,
                "Launch Error",
                str(error),
            )
            return

        self.launch_button.setEnabled(False)
        self.launch_button.setText("Launching Elite Dangerous...")

        QTimer.singleShot(
            5000,
            self.refresh_launch_button,
        )

    def refresh_launch_button(self):
        self.update_launch_button(self.state.game_status)

    def update_journal(self, monitoring: bool):
        self.set_status(
            self.journal_label,
            "● Active" if monitoring else "● Inactive",
            "success" if monitoring else "error",
        )

    def update_artwork(self, asset, description=None):
        self.asset_label.setToolTip(
            str(description) if description else ""
        )

        if asset == self.current_asset and self.asset_label.pixmap():
            return

        self.current_asset = asset
        path = ASSETS_DIR / "logo_large.png"

        if isinstance(asset, str):
            prefix = f"{ASSET_BASE_URL}/ships/"

            if asset.startswith(prefix):
                filename = asset.removeprefix(prefix)

                if (
                    filename
                    and Path(filename).name == filename
                    and filename.endswith(".webp")
                ):
                    candidate = ASSETS_DIR / "ships" / filename

                    if candidate.is_file():
                        path = candidate

        pixmap = QPixmap(str(path))

        if pixmap.isNull():
            pixmap = QPixmap(
                str(ASSETS_DIR / "logo_large.png")
            )

        if pixmap.isNull():
            self.asset_label.clear()
            self.asset_label.setText("No artwork")
            return

        scaled = pixmap.scaled(
            self.asset_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        rounded = QPixmap(scaled.size())
        rounded.fill(Qt.GlobalColor.transparent)

        painter = QPainter(rounded)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        clip = QPainterPath()
        clip.addRoundedRect(
            QRectF(rounded.rect()),
            8.0,
            8.0,
        )

        painter.setClipPath(clip)
        painter.drawPixmap(0, 0, scaled)
        painter.end()

        self.asset_label.setPixmap(rounded)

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

        self.update_artwork(
            activity.get("large_image"),
            activity.get("large_text"),
        )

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