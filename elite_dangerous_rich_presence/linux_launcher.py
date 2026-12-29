import shlex
import shutil
import subprocess
from pathlib import Path

from loguru import logger

from elite_dangerous_rich_presence.linux_paths import STEAM_APP_ID
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.util import LaunchMode


def get_launch_command() -> list[str]:
    """Build a Linux-compatible game launch command."""

    config = settings.elite_dangerous
    arguments = shlex.split(config.arguments)

    if config.launch_mode is LaunchMode.STEAM:
        steam = shutil.which("steam")

        if steam:
            return [steam, "-applaunch", STEAM_APP_ID, *arguments]

        flatpak = shutil.which("flatpak")

        if flatpak:
            result = subprocess.run(
                [flatpak, "info", "com.valvesoftware.Steam"],
                capture_output=True,
                check=False,
            )

            if result.returncode == 0:
                return [
                    flatpak,
                    "run",
                    "com.valvesoftware.Steam",
                    "-applaunch",
                    STEAM_APP_ID,
                    *arguments,
                ]

        raise RuntimeError("Steam installation not found.")

    if config.launch_mode is LaunchMode.EXECUTABLE:
        if not config.path:
            raise RuntimeError("No executable configured.")

        executable = Path(config.path).expanduser()

        if not executable.is_file():
            raise RuntimeError("Configured executable does not exist.")

        return [str(executable.resolve()), *arguments]

    raise RuntimeError(
        "Epic Games launching is not currently supported on Linux."
    )


def launch_elite_dangerous():
    """Launch Elite Dangerous independently of EDRP."""

    command = get_launch_command()

    logger.info("Launching Elite Dangerous")

    return subprocess.Popen(
        command,
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
