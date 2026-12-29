import asyncio

from loguru import logger
from pypresence import AioPresence

from elite_dangerous_rich_presence.app_state import AppState


DISCORD_CLIENT_ID = "535809971867222036"
RECONNECT_INTERVAL = 5
REQUEST_TIMEOUT = 10


class DiscordConnection:
    """Manage Discord IPC without owning the event loop."""

    def __init__(self, state: AppState | None = None):
        self.state = state
        self.presence: AioPresence | None = None
        self.activity: dict | None = None
        self.connected = False

    def set_connected(self, connected: bool):
        self.connected = connected

        if self.state is not None:
            self.state.set_discord_connected(connected)

    async def connect(self) -> bool:
        if self.connected:
            return True

        self.presence = AioPresence(DISCORD_CLIENT_ID)

        try:
            await asyncio.wait_for(
                self.presence.connect(),
                timeout=REQUEST_TIMEOUT,
            )

        except Exception as error:
            logger.debug(
                "Discord connection unavailable: {}",
                type(error).__name__,
            )

            await self.disconnect()
            return False

        self.set_connected(True)
        logger.info("Connected to Discord")

        return True

    async def disconnect(self):
        presence = self.presence

        self.presence = None
        self.set_connected(False)

        if presence is None:
            return

        writer = getattr(presence, "sock_writer", None)

        if writer is None:
            return

        try:
            writer.close()

            await asyncio.wait_for(
                writer.wait_closed(),
                timeout=2,
            )

        except Exception as error:
            logger.debug(
                "Discord socket cleanup: {}",
                type(error).__name__,
            )

    def set_activity(self, activity: dict | None):
        self.activity = (
            dict(activity) if activity is not None else None
        )

        if self.state is not None:
            self.state.set_activity(self.activity)

    async def publish(self) -> bool:
        if not self.connected or self.presence is None:
            return False

        try:
            if self.activity is None:
                await asyncio.wait_for(
                    self.presence.clear(),
                    timeout=REQUEST_TIMEOUT,
                )
            else:
                await asyncio.wait_for(
                    self.presence.update(**self.activity),
                    timeout=REQUEST_TIMEOUT,
                )

            return True

        except Exception as error:
            logger.warning(
                "Discord communication failed: {}",
                type(error).__name__,
            )

            await self.disconnect()
            return False

    async def watch(self):
        """Maintain the connection and publish current activity."""

        try:
            while True:
                if await self.connect():
                    await self.publish()

                await asyncio.sleep(RECONNECT_INTERVAL)

        finally:
            await self.shutdown()

    async def shutdown(self):
        if self.connected:
            self.set_activity(None)
            await self.publish()

        await self.disconnect()

        logger.debug("Discord connection closed")
