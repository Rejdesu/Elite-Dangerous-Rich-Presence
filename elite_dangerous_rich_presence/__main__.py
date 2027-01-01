# ruff: noqa: E402
# Bootstrap logging must initialize before application imports.

import asyncio
import sys

from loguru import logger

from elite_dangerous_rich_presence.app_logging import (
    configure_bootstrap_logging,
    configure_logging,
    shutdown_logging,
)

configure_bootstrap_logging()

from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.theme import apply_theme
from elite_dangerous_rich_presence.activity_tracking import ActivityTracker
from elite_dangerous_rich_presence.app_state import AppState
from elite_dangerous_rich_presence.asset_updater import watch_asset_updates
from elite_dangerous_rich_presence.discord_connection import DiscordConnection
from elite_dangerous_rich_presence.event_processor import EventProcessor
from elite_dangerous_rich_presence.journal_reader import JournalReader
from elite_dangerous_rich_presence.lifecycle import watch_lifecycle
from elite_dangerous_rich_presence.linux_launcher import launch_elite_dangerous
from elite_dangerous_rich_presence.linux_processes import (
    any_active,
    game_active,
    launcher_active,
)
from elite_dangerous_rich_presence.native_notifications import (
    NativeNotifications,
)
from elite_dangerous_rich_presence.settings_app import SettingsApp
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.update_notifications import (
    check_and_notify,
)


async def watch_status(state: AppState, journal_task: asyncio.Task):
    """Synchronize process and journal status with the interface."""

    try:
        while True:
            if game_active():
                state.set_game_status("Running")
            elif launcher_active():
                state.set_game_status("Launcher open")
            else:
                state.set_game_status("Not running")

            state.set_journal_monitoring(not journal_task.done())

            await asyncio.sleep(1)

    finally:
        state.set_journal_monitoring(False)


def build_activity(
    event_processor: EventProcessor,
    activity_tracker: ActivityTracker,
) -> dict:
    """Build Rich Presence using the current user configuration."""

    activity = event_processor.rpc_dict()

    activity["start"] = activity_tracker.timer.get_start(
        settings.rich_presence.timer_mode
    )

    activity["buttons"] = settings.rich_presence.get_buttons()

    return activity


async def watch_presence_settings(
    connection: DiscordConnection,
    event_processor: EventProcessor,
    activity_tracker: ActivityTracker,
):
    """Refresh active Rich Presence when settings change."""

    previous = settings.rich_presence.model_dump()

    while True:
        await asyncio.sleep(0.5)

        current = settings.rich_presence.model_dump()

        if current == previous:
            continue

        previous = current

        if connection.activity is not None:
            connection.set_activity(
                build_activity(
                    event_processor,
                    activity_tracker,
                )
            )


async def backend(state: AppState, window: SettingsApp):
    logger.info(
        "Elite Dangerous Rich Presence - Version {}",
        __version__,
    )

    connection = DiscordConnection(state)
    notifications = NativeNotifications()

    event_queue = asyncio.Queue()
    journal_reader = JournalReader(event_queue)
    event_processor = EventProcessor(state.assets)
    activity_tracker = ActivityTracker()

    journal_task = asyncio.create_task(journal_reader.watch())
    discord_task = asyncio.create_task(connection.watch())

    lifecycle_task = asyncio.create_task(watch_lifecycle(QApplication.instance().quit))

    status_task = asyncio.create_task(watch_status(state, journal_task))

    settings_task = asyncio.create_task(
        watch_presence_settings(
            connection,
            event_processor,
            activity_tracker,
        )
    )

    update_task = asyncio.create_task(check_and_notify(window, notifications))

    def refresh_assets():
        event_processor.reconcile_vessel()
        if connection.activity is not None:
            connection.set_activity(build_activity(event_processor, activity_tracker))
        state.assets_changed.emit()

    asset_task = asyncio.create_task(watch_asset_updates(state.assets, refresh_assets))

    tasks = (
        journal_task,
        discord_task,
        lifecycle_task,
        status_task,
        settings_task,
        update_task,
        asset_task,
    )

    try:
        if settings.elite_dangerous.auto_launch:
            if any_active():
                logger.debug("Elite Dangerous or its launcher is already running")
            else:
                try:
                    logger.info("Automatic game launch enabled")
                    await asyncio.to_thread(launch_elite_dangerous)

                except (RuntimeError, ValueError, OSError) as error:
                    logger.error(
                        "Automatic game launch failed: {}",
                        error,
                    )

        while True:
            event = await event_queue.get()

            try:
                previous_status = event_processor.status
                await event_processor(event)

                if event["event"] == "Status":
                    if event_processor.status is not previous_status:
                        activity_tracker.process_status(event, event_processor.status)
                        connection.set_activity(
                            build_activity(event_processor, activity_tracker)
                        )
                    continue

                activity_tracker.process(event)

                state.set_latest_event(event["event"])

                if event["event"] in {"Shutdown", "LauncherClosed"}:
                    connection.set_activity(None)
                    logger.info("Rich Presence activity cleared")
                else:
                    connection.set_activity(
                        build_activity(
                            event_processor,
                            activity_tracker,
                        )
                    )

                logger.debug("Processed event: {}", event["event"])

            finally:
                event_queue.task_done()

    finally:
        for task in tasks:
            task.cancel()

        try:
            results = await asyncio.gather(
                *tasks,
                return_exceptions=True,
            )

            for result in results:
                if isinstance(result, Exception):
                    logger.error("Backend cleanup error: {}", result)

        finally:
            notifications.disconnect()

        logger.debug("Backend stopped")


def main():
    configure_logging()

    try:
        app = QApplication(sys.argv)
        app.setApplicationName("Elite Dangerous Rich Presence")
        apply_theme(app)

        loop = QEventLoop(app)
        asyncio.set_event_loop(loop)

        state = AppState()

        window = SettingsApp(state)
        window.start()

        with loop:
            backend_task = loop.create_task(backend(state, window))

            try:
                loop.run_forever()

            finally:
                backend_task.cancel()

                results = loop.run_until_complete(
                    asyncio.gather(
                        backend_task,
                        return_exceptions=True,
                    )
                )

                for result in results:
                    if isinstance(result, Exception):
                        logger.error("Application cleanup error: {}", result)

        logger.info("Application stopped")

    finally:
        shutdown_logging()


if __name__ == "__main__":
    main()
