import sys

from loguru import logger

from elite_dangerous_rich_presence.app_paths import (
    LOG_DIR,
    ensure_directories,
)
from elite_dangerous_rich_presence.settings_config import settings


LOG_FORMAT = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
    "{level: <8} | "
    "{name}:{function}:{line} - {message}"
)


def log_filter(record: dict) -> bool:
    """Filter messages using the current logging preference."""
    minimum = logger.level(
        settings.general.log_level.upper()
    ).no

    return record["level"].no >= minimum


def configure_logging() -> None:
    """Configure terminal and persistent file logging."""
    ensure_directories()

    logger.remove()

    logger.add(
        sys.stderr,
        level="DEBUG",
        filter=log_filter,
        format=LOG_FORMAT,
        backtrace=False,
        diagnose=False,
    )

    logger.add(
        LOG_DIR / "edrp_{time:YYYY-MM-DD_HH-mm-ss}.log",
        level="DEBUG",
        filter=log_filter,
        format=LOG_FORMAT,
        rotation="5 MB",
        retention="7 days",
        encoding="utf-8",
        backtrace=False,
        diagnose=False,
    )

    logger.info("Logging initialized")