from PySide6.QtWidgets import (
    QCheckBox,
    QGroupBox,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence.settings_config import (
    settings,
    write_settings_json,
)


class RichPresenceOptions(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.build_interface()

    def build_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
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
                    ("Game mode", "gamemode"),
                    ("Multicrew mode", "multicrew_mode"),
                    ("Multicrew size", "multicrew_size"),
                    ("Elapsed time", "time_elapsed"),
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

        layout.addStretch()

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
