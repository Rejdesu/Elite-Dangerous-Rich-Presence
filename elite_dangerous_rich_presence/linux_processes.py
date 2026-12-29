from datetime import datetime, timezone

import psutil


GAME_NAMES = {"elitedangerous6", "elitedangerous64.exe"}
LAUNCHER_NAMES = {"edlaunch.exe", "elite-launcher"}


def find_process(names: set[str]) -> psutil.Process | None:
    """Find a running process by its name."""
    for process in psutil.process_iter(["name", "status"]):
        try:
            name = process.info["name"] or ""

            if (
                name.lower() in names
                and process.info["status"] != psutil.STATUS_ZOMBIE
            ):
                return process

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return None


def launcher_active() -> bool:
    return find_process(LAUNCHER_NAMES) is not None


def game_active() -> bool:
    return find_process(GAME_NAMES) is not None


def any_active() -> bool:
    return launcher_active() or game_active()


def get_creation_time() -> datetime:
    process = find_process(GAME_NAMES)

    if process is not None:
        try:
            return datetime.fromtimestamp(
                process.create_time(), tz=timezone.utc
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    return datetime.min.replace(tzinfo=timezone.utc)


if __name__ == "__main__":
    print("Launcher active:", launcher_active())
    print("Game active:", game_active())
    print("Game start time:", get_creation_time())
