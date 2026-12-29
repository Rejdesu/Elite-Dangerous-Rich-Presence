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

from elite_dangerous_rich_presence.linux_launcher import (
    launch_elite_dangerous,
)
from elite_dangerous_rich_presence.linux_processes import any_active
from elite_dangerous_rich_presence.settings_config import (
    settings,
    write_settings_json,
)
from elite_dangerous_rich_presence.util import LaunchMode


class EliteDangerousOptions(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.config = settings.elite_dangerous
        self.build_interface()

    def build_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        description = QLabel(
            "Configure how Elite Dangerous is launched on Linux."
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        # Launch configuration
        launch_group = QGroupBox("Launch Configuration")
        launch_layout = QFormLayout(launch_group)

        self.launch_mode = QComboBox()
        self.launch_mode.addItem("Steam (Proton)", LaunchMode.STEAM)
        self.launch_mode.addItem("Custom executable", LaunchMode.EXECUTABLE)
        self.launch_mode.addItem("Epic Games (Unsupported)", LaunchMode.EPIC)

        self.launch_mode.model().item(2).setEnabled(False)

        self.launch_mode.setCurrentIndex(
            self.launch_mode.findData(self.config.launch_mode)
        )

        self.launch_mode.currentIndexChanged.connect(
            self.change_launch_mode
        )

        self.path_field = QLineEdit()
        self.path_field.setText(str(self.config.path))
        self.path_field.setPlaceholderText("Path to a Linux executable")
        self.path_field.editingFinished.connect(self.save_path)

        self.browse_button = QPushButton("Browse...")
        self.browse_button.clicked.connect(self.browse_executable)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.path_field, 1)
        path_layout.addWidget(self.browse_button)

        self.arguments_field = QLineEdit()
        self.arguments_field.setText(self.config.arguments)
        self.arguments_field.setPlaceholderText("Optional launch arguments")
        self.arguments_field.editingFinished.connect(self.save_arguments)

        launch_layout.addRow("Launch method:", self.launch_mode)
        launch_layout.addRow("Executable:", path_layout)
        launch_layout.addRow("Arguments:", self.arguments_field)

        # Automatic launching
        behavior_group = QGroupBox("Application Behavior")
        behavior_layout = QVBoxLayout(behavior_group)

        self.auto_launch = QCheckBox(
            "Launch Elite Dangerous when EDRP starts"
        )
        self.auto_launch.setChecked(self.config.auto_launch)
        self.auto_launch.toggled.connect(self.save_auto_launch)

        behavior_layout.addWidget(self.auto_launch)

        # Manual launching
        game_group = QGroupBox("Game Launcher")
        game_layout = QVBoxLayout(game_group)

        self.launch_button = QPushButton("Launch Elite Dangerous")
        self.launch_button.clicked.connect(self.launch_game)

        game_layout.addWidget(self.launch_button)

        layout.addWidget(launch_group)
        layout.addWidget(behavior_group)
        layout.addWidget(game_group)
        layout.addStretch()

        self.refresh_controls()

    def refresh_controls(self):
        custom = self.config.launch_mode is LaunchMode.EXECUTABLE
        supported = self.config.launch_mode is not LaunchMode.EPIC

        self.path_field.setEnabled(custom)
        self.browse_button.setEnabled(custom)
        self.arguments_field.setEnabled(supported)
        self.launch_button.setEnabled(supported)

        self.path_field.setText(str(self.config.path))

    def save_values(self, **values):
        previous = self.config.model_dump()

        try:
            updated = type(self.config).model_validate(
                {**previous, **values}
            )

            settings.elite_dangerous = updated
            write_settings_json(settings)
            self.config = updated

            return True

        except (ValueError, OSError) as error:
            settings.elite_dangerous = self.config

            QMessageBox.warning(
                self,
                "Settings Error",
                str(error),
            )

            return False

    def change_launch_mode(self):
        mode = self.launch_mode.currentData()

        if mode is LaunchMode.STEAM:
            path = "steam://run/359320"
        elif mode is LaunchMode.EXECUTABLE:
            path = ""
        else:
            return

        if not self.save_values(launch_mode=mode, path=path):
            self.launch_mode.blockSignals(True)
            self.launch_mode.setCurrentIndex(
                self.launch_mode.findData(self.config.launch_mode)
            )
            self.launch_mode.blockSignals(False)

        self.refresh_controls()

    def save_path(self):
        if self.config.launch_mode is LaunchMode.EXECUTABLE:
            self.save_values(path=self.path_field.text().strip())

        self.path_field.setText(str(self.config.path))

    def save_arguments(self):
        self.save_values(arguments=self.arguments_field.text())
        self.arguments_field.setText(self.config.arguments)

    def save_auto_launch(self, checked):
        if not self.save_values(auto_launch=checked):
            self.auto_launch.blockSignals(True)
            self.auto_launch.setChecked(self.config.auto_launch)
            self.auto_launch.blockSignals(False)

    def browse_executable(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Linux Executable",
            self.path_field.text(),
        )

        if path:
            self.path_field.setText(path)
            self.save_path()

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
