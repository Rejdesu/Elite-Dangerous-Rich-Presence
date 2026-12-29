from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGridLayout,
    QFormLayout,
    QLayout,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence.widgets import (
    PageHeader,
    SectionCard,
    SecondaryText,
    ScrollSafeComboBox,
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
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(12)
        layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinimumSize
        )

        layout.addWidget(
            PageHeader(
                "Rich Presence",
                "Choose which information is displayed "
                "in your Discord Rich Presence.",
            )
        )
        layout.addSpacing(4)

        # Displayed information
        information = SectionCard("Displayed Information")

        self.information_grid = QGridLayout()
        self.information_grid.setContentsMargins(0, 0, 0, 0)
        self.information_grid.setHorizontalSpacing(16)
        self.information_grid.setVerticalSpacing(12)

        self.information_controls = []

        options = (
            ("Commander name", "cmdr"),
            ("Power affiliation", "power"),
            ("Current location", "location"),
            ("Current activity", "activity"),
            ("Game mode", "gamemode"),
            ("Multicrew mode", "multicrew_mode"),
            ("Party size", "party_size"),
            ("Ship icon", "ship_icon"),
            ("Ship text", "ship_text"),
        )

        for label, attribute in options:
            checkbox = QCheckBox(label)
            checkbox.setChecked(
                getattr(settings.rich_presence, attribute)
            )

            checkbox.toggled.connect(
                lambda checked, key=attribute, control=checkbox:
                self.set_value(key, checked, control)
            )

            self.information_controls.append(checkbox)

        information.addLayout(self.information_grid)
        layout.addWidget(information)

        # Timer configuration
        timer_group = SectionCard("Elapsed Timer")
        timer_layout = timer_group.content

        self.timer_mode = ScrollSafeComboBox()
        self.timer_mode.addItem("Activity", "activity")
        self.timer_mode.addItem("Session", "session")

        self.timer_mode.setCurrentIndex(
            self.timer_mode.findData(
                settings.rich_presence.timer_mode
            )
        )

        self.timer_description = SecondaryText("")
        self.timer_description.setWordWrap(True)

        self.timer_mode.currentIndexChanged.connect(
            self.change_timer_mode
        )

        timer_form = QFormLayout()
        timer_form.setContentsMargins(0, 0, 0, 0)
        timer_form.setSpacing(10)
        timer_form.addRow("Timer mode:", self.timer_mode)
        timer_layout.addLayout(timer_form)
        timer_layout.addWidget(self.timer_description)

        self.update_timer_description()

        layout.addWidget(timer_group)

        # Custom button configuration
        buttons_group = SectionCard("Custom Buttons")
        buttons_layout = buttons_group.content
        buttons_layout.setSpacing(12)

        buttons_description = SecondaryText(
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

        self.buttons_grid = QGridLayout()
        self.buttons_grid.setContentsMargins(0, 0, 0, 0)
        self.buttons_grid.setHorizontalSpacing(20)
        self.buttons_grid.setVerticalSpacing(16)

        self.button_separator = QFrame()
        self.button_separator.setObjectName("cardSeparator")

        buttons_layout.addLayout(self.buttons_grid)

        layout.addWidget(buttons_group)
        layout.addStretch()

        scroll_area.setWidget(content)
        outer_layout.addWidget(scroll_area)

        self.update_columns(1, False)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if not hasattr(self, "buttons_grid"):
            return

        width = event.size().width()

        if width >= 640:
            columns = 3
        elif width >= 440:
            columns = 2
        else:
            columns = 1

        self.update_columns(columns, width >= 600)

    def update_columns(self, columns, side_by_side):
        if getattr(self, "_grid_state", None) == (
            columns, side_by_side
        ):
            return

        self._grid_state = (columns, side_by_side)

        for column in range(3):
            self.information_grid.setColumnStretch(
                column, int(column < columns)
            )

        for index, checkbox in enumerate(
            self.information_controls
        ):
            self.information_grid.removeWidget(checkbox)
            self.information_grid.addWidget(
                checkbox,
                index // columns,
                index % columns,
            )

        for widget in (
            self.button_1,
            self.button_2,
            self.button_separator,
        ):
            self.buttons_grid.removeWidget(widget)

        if side_by_side:
            self.button_separator.setFixedWidth(1)
            self.button_separator.setMinimumHeight(0)
            self.button_separator.setMaximumHeight(16777215)

            self.buttons_grid.addWidget(self.button_1, 0, 0)
            self.buttons_grid.addWidget(
                self.button_separator, 0, 1
            )
            self.buttons_grid.addWidget(self.button_2, 0, 2)

            self.buttons_grid.setColumnStretch(0, 1)
            self.buttons_grid.setColumnStretch(2, 1)
        else:
            self.button_separator.setMinimumWidth(0)
            self.button_separator.setMaximumWidth(16777215)
            self.button_separator.setFixedHeight(1)

            self.buttons_grid.addWidget(self.button_1, 0, 0)
            self.buttons_grid.addWidget(
                self.button_separator, 1, 0
            )
            self.buttons_grid.addWidget(self.button_2, 2, 0)

            self.buttons_grid.setColumnStretch(0, 1)
            self.buttons_grid.setColumnStretch(2, 0)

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