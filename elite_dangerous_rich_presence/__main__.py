import asyncio
import sys

from loguru import logger
from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.discord_connection import DiscordConnection
from elite_dangerous_rich_presence.event_processor import EventProcessor
from elite_dangerous_rich_presence.journal_reader import JournalReader
from elite_dangerous_rich_presence.lifecycle import watch_lifecycle
from elite_dangerous_rich_presence.linux_launcher import launch_elite_dangerous
from elite_dangerous_rich_presence.linux_processes import any_active
from elite_dangerous_rich_presence.settings_app import SettingsApp
from elite_dangerous_rich_presence.settings_config import settings


async def backend():
    logger.info(
        "Elite Dangerous Rich Presence - Version {}",
        __version__,
    )

    connection = DiscordConnection()

    event_queue = asyncio.Queue()
    journal_reader = JournalReader(event_queue)
    event_processor = EventProcessor()

    journal_task = asyncio.create_task(journal_reader.watch())
    discord_task = asyncio.create_task(connection.watch())
    lifecycle_task = asyncio.create_task(
        watch_lifecycle(QApplication.instance().quit)
    )

    try:
        if settings.elite_dangerous.auto_launch:
            if any_active():
                logger.debug(
                    "Elite Dangerous or its launcher is already running"
                )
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
                await event_processor(event)

                if event["event"] in {"Shutdown", "LauncherClosed"}:
                    connection.set_activity(None)
                    logger.info("Rich Presence activity cleared")
                else:
                    connection.set_activity(
                        event_processor.rpc_dict()
                    )

                logger.debug("Processed event: {}", event["event"])

            finally:
                event_queue.task_done()

    finally:
        journal_task.cancel()
        discord_task.cancel()
        lifecycle_task.cancel()

        results = await asyncio.gather(
            journal_task,
            discord_task,
            lifecycle_task,
            return_exceptions=True,
        )

        for result in results:
            if isinstance(result, Exception):
                logger.error("Backend cleanup error: {}", result)

        logger.debug("Backend stopped")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Elite Dangerous Rich Presence")

    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = SettingsApp()
    window.start()

    with loop:
        backend_task = loop.create_task(backend())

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


if __name__ == "__main__":
    main()
