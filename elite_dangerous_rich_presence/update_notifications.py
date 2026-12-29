from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox

from loguru import logger

from elite_dangerous_rich_presence.native_notifications import (
    NativeNotifications,
)
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.update_checker import (
    UpdateInfo,
    check_for_update,
)


def open_release_page(update: UpdateInfo):
    """Open the release page in the default browser."""

    if not QDesktopServices.openUrl(QUrl(update.release_url)):
        logger.warning("Unable to open release page")


def show_update_dialog(window, update: UpdateInfo):
    """Display a fallback dialog when native notifications fail."""

    message = (
        f"Version {update.latest_version} is available.\n"
        f"Installed version: {update.current_version}"
    )

    if not window.isVisible() or window.isMinimized():
        window.showNormal()

    dialog = QMessageBox(window)
    dialog.setWindowTitle("Update Available")
    dialog.setIcon(QMessageBox.Icon.Information)
    dialog.setText(message)

    view_button = dialog.addButton(
        "View Release",
        QMessageBox.ButtonRole.ActionRole,
    )

    dialog.addButton(QMessageBox.StandardButton.Close)

    view_button.clicked.connect(
        lambda: open_release_page(update)
    )

    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.setModal(False)
    dialog.show()


async def notify_update(
    window,
    update: UpdateInfo,
    notifications: NativeNotifications,
):
    """Display a native update notification or fallback dialog."""

    message = (
        f"Version {update.latest_version} is available.\n"
        f"Installed version: {update.current_version}"
    )

    if await notifications.connect():
        displayed = await notifications.show(
            title="Update Available",
            message=message,
            action_label="View Release",
            callback=lambda: open_release_page(update),
        )

        if displayed:
            return

        notifications.disconnect()

    logger.debug("Using fallback update dialog")

    show_update_dialog(window, update)


async def check_and_notify(
    window,
    notifications: NativeNotifications,
):
    """Check for updates when enabled in the configuration."""

    if not settings.general.check_updates:
        logger.debug("Update checking disabled")
        return

    update = await check_for_update()

    if update is None or not settings.general.check_updates:
        return

    await notify_update(
        window,
        update,
        notifications,
    )