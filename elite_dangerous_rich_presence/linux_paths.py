
from pathlib import Path

import vdf
from loguru import logger


STEAM_APP_ID = "359320"

STEAM_ROOTS = (
    Path.home() / ".local/share/Steam",
    Path.home() / ".steam/steam",
    Path.home() / ".steam/root",
    Path.home() / ".var/app/com.valvesoftware.Steam/data/Steam",
)


def find_steam_libraries() -> list[Path]:
    """Discover Steam installation roots and configured libraries."""
    libraries: list[Path] = []

    def add_library(path: Path) -> None:
        path = path.expanduser().resolve()

        if path.is_dir() and path not in libraries:
            libraries.append(path)

    for root in STEAM_ROOTS:
        if not root.is_dir():
            continue

        add_library(root)

        config = root / "steamapps/libraryfolders.vdf"

        if not config.is_file():
            continue

        try:
            with config.open(encoding="utf-8") as file:
                data = vdf.load(file)

            folders = data.get("libraryfolders", {})

            for key, entry in folders.items():
                if not key.isdigit():
                    continue

                if isinstance(entry, dict):
                    path = entry.get("path")
                elif isinstance(entry, str):
                    path = entry
                else:
                    continue

                if path:
                    add_library(Path(path))

        except (OSError, ValueError, TypeError) as error:
            logger.warning(
                "Unable to read Steam library configuration: {}",
                error,
            )

    return libraries


def find_journal_path() -> Path | None:
    """Locate the Elite Dangerous Proton journal directory."""
    for library in find_steam_libraries():
        users_path = (
            library
            / "steamapps/compatdata"
            / STEAM_APP_ID
            / "pfx/drive_c/users"
        )

        for path in users_path.glob(
            "*/Saved Games/Frontier Developments/Elite Dangerous"
        ):
            if path.is_dir():
                return path.resolve()

    return None


if __name__ == "__main__":
    print("Steam libraries:")

    for library in find_steam_libraries():
        print(f"  {library}")

    print("\nElite Dangerous journal directory:")
    print(f"  {find_journal_path()}")
