import asyncio

from dbus_next import BusType
from dbus_next.aio import MessageBus
from loguru import logger


SERVICE = "org.freedesktop.Notifications"
OBJECT_PATH = "/org/freedesktop/Notifications"
INTERFACE = "org.freedesktop.Notifications"

APP_NAME = "Elite Dangerous Rich Presence"
REQUEST_TIMEOUT = 5.0


class NativeNotifications:
    def __init__(self):
        self.bus = None
        self.interface = None
        self.callbacks = {}

    async def connect(self) -> bool:
        """Connect to the desktop notification service."""

        try:
            self.bus = MessageBus(bus_type=BusType.SESSION)

            await asyncio.wait_for(
                self.bus.connect(),
                timeout=REQUEST_TIMEOUT,
            )

            introspection = await asyncio.wait_for(
                self.bus.introspect(SERVICE, OBJECT_PATH),
                timeout=REQUEST_TIMEOUT,
            )

            proxy = self.bus.get_proxy_object(
                SERVICE,
                OBJECT_PATH,
                introspection,
            )

            self.interface = proxy.get_interface(INTERFACE)

            capabilities = await asyncio.wait_for(
                self.interface.call_get_capabilities(),
                timeout=REQUEST_TIMEOUT,
            )

            if "actions" not in capabilities:
                logger.debug("Native notification actions unavailable")
                self.disconnect()
                return False

            self.interface.on_action_invoked(
                self.on_action_invoked
            )

            self.interface.on_notification_closed(
                self.on_notification_closed
            )

            logger.debug("Native notification service connected")

            return True

        except Exception as error:
            logger.warning(
                "Native notification connection failed: {}",
                type(error).__name__,
            )

            self.disconnect()
            return False

    async def show(
        self,
        title: str,
        message: str,
        action_label: str,
        callback,
        timeout: int = 10000,
    ) -> bool:
        """Display a notification with an interactive action."""

        if self.interface is None:
            return False

        try:
            notification_id = await asyncio.wait_for(
                self.interface.call_notify(
                    APP_NAME,
                    0,
                    "dialog-information",
                    title,
                    message,
                    ["open", action_label],
                    {},
                    timeout,
                ),
                timeout=REQUEST_TIMEOUT,
            )

            self.callbacks[notification_id] = callback

            logger.debug(
                "Native notification displayed: {}",
                notification_id,
            )

            return True

        except Exception as error:
            logger.warning(
                "Native notification failed: {}",
                type(error).__name__,
            )

            return False

    def on_action_invoked(self, notification_id, action_key):
        """Execute the callback for a selected action."""

        if action_key != "open":
            return

        callback = self.callbacks.pop(notification_id, None)

        if callback is not None:
            try:
                callback()

            except Exception as error:
                logger.warning(
                    "Notification callback failed: {}",
                    type(error).__name__,
                )

    def on_notification_closed(self, notification_id, reason):
        """Remove callbacks belonging to closed notifications."""

        self.callbacks.pop(notification_id, None)

    def disconnect(self):
        """Release the notification service connection."""

        self.callbacks.clear()

        if self.bus is not None and self.bus.connected:
            self.bus.disconnect()

        self.interface = None
        self.bus = None