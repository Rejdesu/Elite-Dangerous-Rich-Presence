import asyncio

from loguru import logger
from pypresence import AioPresence

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.event_processor import EventProcessor
from elite_dangerous_rich_presence.journal_reader import JournalReader


DISCORD_CLIENT_ID = "535809971867222036"


async def main():
    logger.info(
        "Elite Dangerous Rich Presence - Version {}",
        __version__,
    )

    presence = AioPresence(DISCORD_CLIENT_ID)
    await presence.connect()

    logger.info("Connected to Discord")

    event_queue = asyncio.Queue()
    journal_reader = JournalReader(event_queue)
    event_processor = EventProcessor()

    journal_task = asyncio.create_task(journal_reader.watch())

    try:
        while True:
            event = await event_queue.get()

            try:
                await event_processor(event)

                if event["event"] in {"Shutdown", "LauncherClosed"}:
                    await presence.clear()
                    logger.info("Rich Presence cleared")
                else:
                    await presence.update(
                        **event_processor.rpc_dict()
                    )

                logger.debug("Processed event: {}", event["event"])

            finally:
                event_queue.task_done()

    finally:
        journal_task.cancel()
        await asyncio.gather(
            journal_task,
            return_exceptions=True,
        )

        try:
            await presence.clear()
        finally:
            presence.sock_writer.close()
            await presence.sock_writer.wait_closed()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application stopped")
