from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGroupBox,
    QLabel,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence.settings_config import (
    settings,
    write_settings_json,
)
from elite_dangerous_rich_presence.user_controls.custom_button import (
    CustomButtonOptions,
)


class RichPresenceOptions(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.build_interface()

    def build_interface(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()

        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(16)

        description = QLabel(
            "Choose which information is displayed "
            "in your Discord Rich Presence."
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        groups = (
            (
                "Commander Information",
                (
                    ("Commander name", "cmdr"),
                    ("Power affiliation", "power"),
                ),
            ),
            (
                "Activity Information",
                (
                    ("Current location", "location"),
                    ("Current activity", "activity"),
                ),
            ),
            (
                "Party Information",
                (
                    ("Game mode", "gamemode"),
                    ("Multicrew mode", "multicrew_mode"),
                    ("Party size", "party_size"),
                ),
            ),
            (
                "Vessel Information",
                (
                    ("Ship icon", "ship_icon"),
                    ("Ship text", "ship_text"),
                ),
            ),
        )

        for title, options in groups:
            group = QGroupBox(title)
            group_layout = QVBoxLayout(group)

            for label, attribute in options:
                checkbox = QCheckBox(label)
                checkbox.setChecked(
                    getattr(settings.rich_presence, attribute)
                )

                checkbox.toggled.connect(
                    lambda checked, key=attribute, control=checkbox:
                    self.set_value(key, checked, control)
                )

                group_layout.addWidget(checkbox)

            layout.addWidget(group)

        # Timer configuration
        timer_group = QGroupBox("Elapsed Timer")
        timer_layout = QVBoxLayout(timer_group)

        self.timer_mode = QComboBox()
        self.timer_mode.addItem("Activity", "activity")
        self.timer_mode.addItem("Session", "session")

        self.timer_mode.setCurrentIndex(
            self.timer_mode.findData(
                settings.rich_presence.timer_mode
            )
        )

        self.timer_description = QLabel()
        self.timer_description.setWordWrap(True)

        self.timer_mode.currentIndexChanged.connect(
            self.change_timer_mode
        )

        timer_layout.addWidget(QLabel("Timer mode:"))
        timer_layout.addWidget(self.timer_mode)
        timer_layout.addWidget(self.timer_description)

        self.update_timer_description()

        layout.addWidget(timer_group)

        # Custom button configuration
        buttons_group = QGroupBox("Custom Buttons")
        buttons_layout = QVBoxLayout(buttons_group)
        buttons_layout.setSpacing(12)

        buttons_description = QLabel(
            "Configure up to two optional links displayed "
            "on your Discord profile. Click Apply to save "
            "each button's configuration."
        )
        buttons_description.setWordWrap(True)

        buttons_layout.addWidget(buttons_description)

        self.button_1 = CustomButtonOptions(
            "Button 1",
            "button_1",
        )

        self.button_2 = CustomButtonOptions(
            "Button 2",
            "button_2",
        )

        buttons_layout.addWidget(self.button_1)
        buttons_layout.addWidget(self.button_2)

        layout.addWidget(buttons_group)
        layout.addStretch()

        scroll_area.setWidget(content)
        outer_layout.addWidget(scroll_area)

    def update_timer_description(self):
        descriptions = {
            "activity": (
                "Resets the timer whenever your "
                "current gameplay activity changes."
            ),
            "session": (
                "Tracks the total elapsed time "
                "of your current game session."
            ),
        }

        mode = self.timer_mode.currentData()

        self.timer_description.setText(
            descriptions.get(mode, "")
        )

    def change_timer_mode(self, index):
        previous = settings.rich_presence.timer_mode
        mode = self.timer_mode.itemData(index)

        try:
            settings.rich_presence.timer_mode = mode
            write_settings_json(settings)

        except (ValueError, OSError) as error:
            settings.rich_presence.timer_mode = previous

            self.timer_mode.blockSignals(True)
            self.timer_mode.setCurrentIndex(
                self.timer_mode.findData(previous)
            )
            self.timer_mode.blockSignals(False)

            QMessageBox.warning(
                self,
                "Settings Error",
                str(error),
            )

        self.update_timer_description()

    def set_value(self, attribute, value, checkbox):
        previous = getattr(settings.rich_presence, attribute)

        try:
            setattr(settings.rich_presence, attribute, value)
            write_settings_json(settings)

        except (ValueError, OSError) as error:
            setattr(settings.rich_presence, attribute, previous)

            checkbox.blockSignals(True)
            checkbox.setChecked(previous)
            checkbox.blockSignals(False)

            QMessageBox.warning(
                self,
                "Settings Error",
                str(error),
            )