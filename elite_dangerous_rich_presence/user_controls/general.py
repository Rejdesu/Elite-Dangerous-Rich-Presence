from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence.linux_paths import find_journal_path
from elite_dangerous_rich_presence.settings_config import (
    settings,
    write_settings_json,
)


class GeneralOptions(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.build_interface()

    def build_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # Application behavior
        behavior_group = QGroupBox("Application Behavior")
        behavior_layout = QVBoxLayout(behavior_group)

        options = (
            ("Start minimized to tray", "auto_tray"),
            ("Close with game", "auto_close"),
            ("Check for updates", "check_updates"),
        )

        for label, attribute in options:
            checkbox = QCheckBox(label)
            checkbox.setChecked(
                getattr(settings.general, attribute)
            )

            checkbox.toggled.connect(
                lambda checked, key=attribute:
                self.set_value(key, checked)
            )

            behavior_layout.addWidget(checkbox)

        # Journal directory
        journal_group = QGroupBox("Journal Directory")
        journal_layout = QVBoxLayout(journal_group)

        description = QLabel(
            "The directory containing Elite Dangerous journal files."
        )
        description.setWordWrap(True)

        self.journal_path = QLineEdit()
        self.journal_path.setPlaceholderText(
            "Enter a journal directory"
        )
        self.journal_path.setText(
            str(settings.general.journal_path or "")
        )
        self.journal_path.editingFinished.connect(
            self.validate_journal_path
        )

        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self.browse_journal_path)

        reset_button = QPushButton("Auto-detect")
        reset_button.clicked.connect(self.reset_journal_path)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.journal_path, 1)
        path_layout.addWidget(browse_button)

        journal_layout.addWidget(description)
        journal_layout.addLayout(path_layout)
        journal_layout.addWidget(reset_button)

        # Logging
        logging_group = QGroupBox("Logging")
        logging_layout = QFormLayout(logging_group)

        log_level = QComboBox()
        log_level.addItems([
            "Debug",
            "Info",
            "Warning",
            "Error",
        ])
        log_level.setCurrentText(settings.general.log_level)

        log_level.currentTextChanged.connect(
            lambda value: self.set_value("log_level", value)
        )

        logging_layout.addRow("Logging level:", log_level)

        layout.addWidget(behavior_group)
        layout.addWidget(journal_group)
        layout.addWidget(logging_group)
        layout.addStretch()

    def set_value(self, attribute, value):
        previous = getattr(settings.general, attribute)

        try:
            setattr(settings.general, attribute, value)
            write_settings_json(settings)

        except (ValueError, OSError) as error:
            setattr(settings.general, attribute, previous)

            QMessageBox.warning(
                self,
                "Settings Error",
                str(error),
            )

    def validate_journal_path(self):
        previous = settings.general.journal_path
        value = self.journal_path.text().strip()

        try:
            settings.general.journal_path = value or None
            write_settings_json(settings)

        except (ValueError, OSError) as error:
            settings.general.journal_path = previous

            QMessageBox.warning(
                self,
                "Invalid Journal Directory",
                str(error),
            )

        self.journal_path.setText(
            str(settings.general.journal_path or "")
        )

    def browse_journal_path(self):
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Journal Directory",
            self.journal_path.text(),
        )

        if directory:
            self.journal_path.setText(directory)
            self.validate_journal_path()

    def reset_journal_path(self):
        directory = find_journal_path()

        if directory is None:
            QMessageBox.warning(
                self,
                "Journal Directory Not Found",
                "Automatic journal discovery was unsuccessful.",
            )
            return

        self.journal_path.setText(str(directory))
        self.validate_journal_path()
