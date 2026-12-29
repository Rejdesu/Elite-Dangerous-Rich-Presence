from pydantic import ValidationError
from PySide6.QtWidgets import (
    QCheckBox,
    QWidget,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from elite_dangerous_rich_presence.widgets import (
    SecondaryText,
)

from elite_dangerous_rich_presence.settings_config import (
    ButtonSettings,
    settings,
    write_settings_json,
)


class CustomButtonOptions(QWidget):
    """Configuration widget for one Discord button."""

    def __init__(self, title, attribute, parent=None):
        super().__init__(parent)
        self.title = title

        self.attribute = attribute

        self.build_interface()
        self.load_settings()

    def build_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(10)

        heading = QLabel(self.title)
        heading.setObjectName("cardHeading")
        layout.addWidget(heading)

        self.enabled = QCheckBox("Enable button")

        self.label_input = QLineEdit()
        self.label_input.setMaxLength(32)
        self.label_input.setPlaceholderText("Example: Inara Profile")

        self.url_input = QLineEdit()
        self.url_input.setMaxLength(512)
        self.url_input.setPlaceholderText("https://example.com/")

        self.save_button = QPushButton("Apply")
        self.save_button.clicked.connect(self.save_settings)

        layout.addWidget(self.enabled)
        layout.addWidget(SecondaryText("Button label:"))
        layout.addWidget(self.label_input)
        layout.addWidget(SecondaryText("Button URL:"))
        layout.addWidget(self.url_input)
        layout.addWidget(self.save_button)

    def load_settings(self):
        config = getattr(
            settings.rich_presence,
            self.attribute,
        )

        self.enabled.setChecked(config.enabled)
        self.label_input.setText(config.label)
        self.url_input.setText(config.url)

    def show_error(self, message):
        QMessageBox.warning(
            self,
            "Button Settings Error",
            message,
        )

    @staticmethod
    def format_validation_error(error):
        messages = []

        for detail in error.errors():
            error_type = detail["type"]
            message = detail["msg"]

            if error_type.startswith("url_"):
                message = (
                    "Enter a valid URL beginning "
                    "with http:// or https://."
                )
            else:
                message = message.removeprefix("Value error, ")

                if not message.endswith("."):
                    message += "."

            messages.append(message)

        return "\n".join(dict.fromkeys(messages))

    def save_settings(self):
        previous = getattr(
            settings.rich_presence,
            self.attribute,
        )

        try:
            config = ButtonSettings(
                enabled=self.enabled.isChecked(),
                label=self.label_input.text(),
                url=self.url_input.text(),
            )

            setattr(
                settings.rich_presence,
                self.attribute,
                config,
            )

            write_settings_json(settings)

        except ValidationError as error:
            setattr(
                settings.rich_presence,
                self.attribute,
                previous,
            )

            self.show_error(
                self.format_validation_error(error)
            )

            return

        except (ValueError, OSError) as error:
            setattr(
                settings.rich_presence,
                self.attribute,
                previous,
            )

            self.show_error(
                f"Unable to save button settings.\n\n{error}"
            )

            return

        self.load_settings()