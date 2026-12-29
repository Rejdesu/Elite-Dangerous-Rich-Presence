import sys

from loguru import logger

from elite_dangerous_rich_presence.app_paths import (
    LOG_DIR,
    ensure_directories,
)


LOG_FORMAT = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
    "{level: <8} | "
    "{name}:{function}:{line} - {message}"
)

_runtime_settings = None
_initialized = False


def log_filter(record: dict) -> bool:
    """Filter messages using bootstrap or runtime preferences."""
    if _runtime_settings is None:
        minimum = logger.level("INFO").no
    else:
        minimum = logger.level(
            _runtime_settings.general.log_level.upper()
        ).no

    return record["level"].no >= minimum


def configure_bootstrap_logging() -> None:
    """Initialize logging before loading application settings."""
    global _initialized

    if _initialized:
        return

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

    _initialized = True

    logger.info("Bootstrap logging initialized")


def configure_logging() -> None:
    """Apply runtime logging preferences."""
    global _runtime_settings

    configure_bootstrap_logging()

    from elite_dangerous_rich_presence.settings_config import settings

    _runtime_settings = settings

    logger.info("Logging initialized")


def shutdown_logging() -> None:
    """Close logging sinks and reset initialization state."""
    global _initialized, _runtime_settings

    logger.remove()

    _runtime_settings = None
    _initialized = False