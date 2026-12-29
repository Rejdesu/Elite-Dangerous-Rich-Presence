from pathlib import Path

STEAM_APP_ID = "359320"

STEAM_ROOTS = (
    Path.home() / ".local/share/Steam",
    Path.home() / ".steam/steam",
    Path.home() / ".var/app/com.valvesoftware.Steam/data/Steam",
)


def find_journal_path() -> Path | None:
    """Locate the Elite Dangerous Proton journal directory."""
    for root in STEAM_ROOTS:
        users_path = (
            root / "steamapps/compatdata"
            / STEAM_APP_ID / "pfx/drive_c/users"
        )

        for path in users_path.glob(
            "*/Saved Games/Frontier Developments/Elite Dangerous"
        ):
            if path.is_dir():
                return path.resolve()

    return None


if __name__ == "__main__":
    print(find_journal_path())
