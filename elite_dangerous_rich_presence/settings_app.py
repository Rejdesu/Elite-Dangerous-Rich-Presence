import sys
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.theme import apply_theme
from elite_dangerous_rich_presence.status_bar import ApplicationStatusBar
from elite_dangerous_rich_presence.user_controls.about import AboutOptions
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
        self.configure_window_size()

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "elite-dangerous-clean.ico"
        )

        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.build_interface()

    def configure_window_size(self):
        """Set fixed dimensions within available desktop space."""

        width = 860
        height = 722

        screen = self.screen() or QApplication.primaryScreen()

        if screen is not None:
            available = screen.availableGeometry()

            width = min(width, int(available.width() * 0.90))
            height = min(height, int(available.height() * 0.90))

        self.setFixedSize(width, height)

    def build_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 16, 16, 16)
        sidebar_layout.setSpacing(12)

        title = QLabel("EDRP")
        title.setObjectName("sidebarTitle")

        subtitle = QLabel("Elite Dangerous\nRich Presence")
        subtitle.setObjectName("sidebarSubtitle")

        header = QVBoxLayout()
        header.setSpacing(4)
        header.addWidget(title)
        header.addWidget(subtitle)

        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        self.navigation.setSpacing(4)
        self.navigation.setIconSize(QSize(20, 20))

        self.navigation_icons = []

        assets = Path(__file__).resolve().parent / "ui_assets"

        categories = (
            ("Overview", "overview"),
            ("General", "general"),
            ("Rich Presence", "rich_presence"),
            ("Elite Dangerous", "elite_dangerous"),
            ("About", "about"),
        )

        for label, name in categories:
            inactive = QIcon(
                str(assets / f"nav_{name}_inactive.svg")
            )
            active = QIcon(
                str(assets / f"nav_{name}_active.svg")
            )

            self.navigation_icons.append((inactive, active))

            item = QListWidgetItem(inactive, label)
            item.setSizeHint(QSize(0, 44))
            self.navigation.addItem(item)

        self.navigation.currentRowChanged.connect(
            self.update_navigation_icons
        )

        version = QLabel(f"Version {__version__}")
        version.setObjectName("sidebarVersion")

        top_separator = QFrame()
        top_separator.setObjectName("sidebarSeparator")
        top_separator.setFixedHeight(1)

        bottom_separator = QFrame()
        bottom_separator.setObjectName("sidebarSeparator")
        bottom_separator.setFixedHeight(1)

        sidebar_layout.addLayout(header)
        sidebar_layout.addWidget(top_separator)
        sidebar_layout.addWidget(self.navigation, 1)
        sidebar_layout.addWidget(bottom_separator)
        sidebar_layout.addWidget(version)

        # Main content
        self.pages = QStackedWidget()

        self.overview = OverviewOptions(self.state)

        self.pages.addWidget(self.overview)
        self.pages.addWidget(GeneralOptions())
        self.pages.addWidget(RichPresenceOptions())
        self.pages.addWidget(EliteDangerousOptions())
        self.pages.addWidget(AboutOptions(self.windowIcon()))

        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)

        self.navigation.setCurrentRow(0)

        self.setStatusBar(
            ApplicationStatusBar(self.state, self)
        )

    def update_navigation_icons(self, selected_row):
        for index, (inactive, active) in enumerate(
            self.navigation_icons
        ):
            item = self.navigation.item(index)
            item.setIcon(
                active if index == selected_row else inactive
            )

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
    apply_theme(app)

    window = SettingsApp()
    window.start()

    sys.exit(app.exec())