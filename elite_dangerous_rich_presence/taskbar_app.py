from pathlib import Path

from loguru import logger
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QMenu,
    QMessageBox,
    QStyle,
    QSystemTrayIcon,
)

from elite_dangerous_rich_presence.linux_launcher import (
    launch_elite_dangerous,
)
from elite_dangerous_rich_presence.linux_processes import any_active


class TaskbarApp(QSystemTrayIcon):
    def __init__(self, window):
        super().__init__(window)

        self.window = window
        self.notification_callback = None

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "elite-dangerous-clean.ico"
        )

        icon = QIcon(str(icon_path))

        if icon.isNull():
            icon = QApplication.style().standardIcon(
                QStyle.StandardPixmap.SP_ComputerIcon
            )

        self.setIcon(icon)
        self.setToolTip("Elite Dangerous Rich Presence")

        self.menu = QMenu(window)

        self.toggle_action = self.menu.addAction(
            "Show / Hide Window"
        )
        self.toggle_action.triggered.connect(self.toggle_window)

        self.launch_action = self.menu.addAction(
            "Launch Elite Dangerous"
        )
        self.launch_action.triggered.connect(self.launch_game)

        self.menu.addSeparator()

        self.quit_action = self.menu.addAction("Quit")
        self.quit_action.triggered.connect(self.quit_application)

        self.setContextMenu(self.menu)

        self.activated.connect(self.on_activated)
        self.messageClicked.connect(self.on_message_clicked)

    def start(self) -> bool:
        """Enable the tray icon when supported."""

        if not self.isSystemTrayAvailable():
            logger.warning("System tray unavailable")
            return False

        self.show()
        logger.debug("System tray initialized")

        return True

    def show_window(self):
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def toggle_window(self):
        if self.window.isVisible() and not self.window.isMinimized():
            self.window.hide()
        else:
            self.show_window()

    def on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_window()

    def launch_game(self):
        if any_active():
            self.showMessage(
                "Elite Dangerous",
                "The game or its launcher is already running.",
            )
            return

        try:
            launch_elite_dangerous()

        except (RuntimeError, ValueError, OSError) as error:
            self.show_window()

            QMessageBox.warning(
                self.window,
                "Launch Error",
                str(error),
            )

    def show_toast(self, message, toast_callback=None):
        self.notification_callback = toast_callback

        self.showMessage(
            "Elite Dangerous Rich Presence",
            message,
            QSystemTrayIcon.MessageIcon.Information,
            5000,
        )

    def on_message_clicked(self):
        callback = self.notification_callback
        self.notification_callback = None

        if callback is not None:
            callback()

    def quit_application(self):
        self.hide()
        QApplication.instance().quit()
