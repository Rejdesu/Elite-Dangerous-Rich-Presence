import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.app_state import AppState
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.taskbar_app import TaskbarApp
from elite_dangerous_rich_presence.user_controls.overview import OverviewOptions
from elite_dangerous_rich_presence.user_controls.general import GeneralOptions
from elite_dangerous_rich_presence.user_controls.rich_presence import (
    RichPresenceOptions,
)
from elite_dangerous_rich_presence.user_controls.elite_dangerous import (
    EliteDangerousOptions,
)


class SettingsApp(QMainWindow):
    def __init__(self, state: AppState | None = None):
        super().__init__()

        self.state = state if state is not None else AppState()

        self.tray = None
        self.tray_available = False

        self.setWindowTitle("Elite Dangerous Rich Presence")
        self.resize(900, 600)
        self.setMinimumSize(720, 480)

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "elite-dangerous-clean.ico"
        )

        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.build_interface()

    def build_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(16)

        # Sidebar
        sidebar = QWidget()
        sidebar.setFixedWidth(180)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("EDRP")
        font = title.font()
        font.setPointSize(22)
        font.setBold(True)
        title.setFont(font)

        subtitle = QLabel("Elite Dangerous\nRich Presence")

        self.navigation = QListWidget()
        self.navigation.setSpacing(4)

        self.navigation.addItems([
            "Overview",
            "General",
            "Rich Presence",
            "Elite Dangerous",
            "Profiles",
            "About",
        ])

        version = QLabel(f"Version {__version__}")

        sidebar_layout.addWidget(title)
        sidebar_layout.addWidget(subtitle)
        sidebar_layout.addSpacing(16)
        sidebar_layout.addWidget(self.navigation, 1)
        sidebar_layout.addWidget(version)

        # Main content
        self.pages = QStackedWidget()

        self.overview = OverviewOptions(self.state)

        self.pages.addWidget(self.overview)
        self.pages.addWidget(GeneralOptions())
        self.pages.addWidget(RichPresenceOptions())
        self.pages.addWidget(EliteDangerousOptions())

        self.add_page(
            "Profiles",
            "Manage, import and export configuration profiles.",
        )

        self.add_page(
            "About",
            "Elite Dangerous Rich Presence for Linux.\n\n"
            "Original project by VeeLume.\n"
            "Licensed under the MIT License.",
        )

        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)

        self.navigation.setCurrentRow(0)

        self.statusBar().showMessage("Ready")

    def add_page(self, title: str, description: str):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 8, 16, 16)

        heading = QLabel(title)
        font = heading.font()
        font.setPointSize(20)
        font.setBold(True)
        heading.setFont(font)

        text = QLabel(description)
        text.setWordWrap(True)
        text.setAlignment(Qt.AlignmentFlag.AlignTop)

        layout.addWidget(heading)
        layout.addWidget(text)
        layout.addStretch()

        self.pages.addWidget(page)

    def initialize_tray(self):
        self.tray = TaskbarApp(self)
        self.tray_available = self.tray.start()

        QApplication.instance().setQuitOnLastWindowClosed(
            not self.tray_available
        )

    def start(self):
        self.initialize_tray()

        if settings.general.auto_tray and self.tray_available:
            self.hide()
        else:
            self.show()

    def closeEvent(self, event):
        if (
            self.tray_available
            and self.tray.isVisible()
            and self.tray.isSystemTrayAvailable()
        ):
            event.ignore()
            self.hide()
        else:
            QApplication.instance().quit()
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Elite Dangerous Rich Presence")

    window = SettingsApp()
    window.start()

    sys.exit(app.exec())
