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
    QScrollArea,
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
        self.pages.addWidget(self.build_about_page())

        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)

        self.navigation.setCurrentRow(0)

        self.statusBar().showMessage("Ready")

    def build_about_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 8, 16, 16)
        layout.setSpacing(12)

        heading = QLabel("About")
        font = heading.font()
        font.setPointSize(20)
        font.setBold(True)
        heading.setFont(font)

        description = QLabel(
            "Elite Dangerous Rich Presence for Linux.\n\n"
            "A standalone application that displays your in-game "
            "activity through Discord Rich Presence."
        )
        description.setWordWrap(True)

        credits = QLabel(
            "<b>Development</b><br><br>"
            "Original project: "
            '<a href="https://github.com/VeeLume">'
            "VeeLume</a><br>"
            "Linux port: "
            '<a href="https://github.com/Rejdesu">'
            "Rejdesu</a><br><br>"
            "Version: " + str(__version__)
        )
        credits.setWordWrap(True)
        credits.setOpenExternalLinks(True)

        links = QLabel(
            "<b>Project links</b><br><br>"
            '<a href="https://github.com/Rejdesu/'
            'Elite-Dangerous-Rich-Presence">'
            "Linux fork</a><br>"
            '<a href="https://github.com/VeeLume/'
            'Elite-Dangerous-Rich-Presence">'
            "Original repository</a>"
        )
        links.setWordWrap(True)
        links.setOpenExternalLinks(True)

        license_text = QLabel(
            "<b>Software license</b><br><br>"
            "MIT License<br>"
            "Copyright (c) 2019 VeeLume<br><br>"
            "The software is licensed under the MIT License. "
            "Third-party artwork remains subject to its "
            "respective rights and usage terms."
        )
        license_text.setWordWrap(True)

        attribution = QLabel(
            "<b>Artwork attribution</b><br><br>"
            "Elite Dangerous Rich Presence was created using "
            "assets and imagery from Elite Dangerous, with the "
            "permission of Frontier Developments plc, for "
            "non-commercial purposes. It is not endorsed by nor "
            "reflects the views or opinions of Frontier "
            "Developments and no employee of Frontier "
            "Developments was involved in the making of it."
            "<br><br>"
            '<a href="https://forums.frontier.co.uk/threads/'
            'elite-dangerous-media-usage-rules.510879/">'
            "Elite Dangerous Media Usage Rules</a>"
        )
        attribution.setWordWrap(True)
        attribution.setOpenExternalLinks(True)

        layout.addWidget(heading)
        layout.addWidget(description)
        layout.addWidget(credits)
        layout.addWidget(links)
        layout.addWidget(license_text)
        layout.addWidget(attribution)
        layout.addStretch()

        scroll.setWidget(page)

        return scroll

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