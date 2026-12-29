import asyncio
import time
from typing import Callable

from loguru import logger

from elite_dangerous_rich_presence.linux_processes import any_active
from elite_dangerous_rich_presence.settings_config import settings


CHECK_INTERVAL = 1
CLOSE_GRACE_PERIOD = 2


async def watch_lifecycle(on_close: Callable[[], None]):
    """Automatically close EDRP after Elite Dangerous exits."""

    seen_active = False
    inactive_since = None

    while True:
        if any_active():
            seen_active = True
            inactive_since = None

        elif not settings.general.auto_close:
            inactive_since = None

        elif seen_active:
            if inactive_since is None:
                inactive_since = time.monotonic()

            elif time.monotonic() - inactive_since >= CLOSE_GRACE_PERIOD:
                logger.info(
                    "Elite Dangerous closed. Automatically stopping EDRP."
                )

                on_close()
                return

        await asyncio.sleep(CHECK_INTERVAL)
