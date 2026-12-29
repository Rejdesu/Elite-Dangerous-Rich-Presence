import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from loguru import logger

from elite_dangerous_rich_presence.linux_paths import find_journal_path
from elite_dangerous_rich_presence.util import LaunchMode


def recover_paths(data: dict) -> dict:
    """Recover unavailable paths without resetting other preferences."""
    general = data.get("general")

    if isinstance(general, dict):
        journal = general.get("journal_path")

        if isinstance(journal, str):
            path = Path(os.path.expandvars(journal)).expanduser()

            if not path.is_dir():
                discovered = find_journal_path()

                general["journal_path"] = (
                    str(discovered) if discovered else None
                )

                logger.warning(
                    "Configured journal directory is unavailable"
                )

    elite = data.get("elite_dangerous")

    if isinstance(elite, dict):
        executable = elite.get("path")

        if (
            elite.get("launch_mode") == LaunchMode.EXECUTABLE.value
            and isinstance(executable, str)
            and executable
        ):
            path = Path(os.path.expandvars(executable)).expanduser()

            if not path.is_file():
                elite["path"] = ""
                elite["auto_launch"] = False

                logger.warning(
                    "Configured game executable is unavailable"
                )

    return data


def load_configuration(path: Path) -> dict:
    """Read configuration and recover unavailable paths."""
    if not path.exists():
        return {}

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Configuration must contain a JSON object")

    return recover_paths(data)


def backup_invalid_configuration(path: Path) -> Path:
    """Preserve an invalid configuration before recovery."""
    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d-%H%M%S"
    )

    unique_id = uuid4().hex[:8]

    backup = path.with_name(
        f"{path.stem}.invalid-{timestamp}-{unique_id}{path.suffix}"
    )

    path.rename(backup)

    logger.warning(
        "Invalid configuration preserved at {}", backup
    )

    return backup