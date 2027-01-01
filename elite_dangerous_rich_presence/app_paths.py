import os
from pathlib import Path


APP_NAME = "edrp"


def xdg_directory(variable: str, default: Path) -> Path:
    """Resolve an XDG base directory."""
    value = os.environ.get(variable)

    if value:
        path = Path(value)

        if path.is_absolute():
            return path

    return default


CONFIG_DIR = (
    xdg_directory(
        "XDG_CONFIG_HOME",
        Path.home() / ".config",
    )
    / APP_NAME
)

STATE_DIR = (
    xdg_directory(
        "XDG_STATE_HOME",
        Path.home() / ".local" / "state",
    )
    / APP_NAME
)

DATA_DIR = xdg_directory("XDG_DATA_HOME", Path.home() / ".local" / "share") / APP_NAME
ASSET_DATA_DIR = DATA_DIR / "assets"

LOG_DIR = STATE_DIR / "logs"
SETTINGS_FILE = CONFIG_DIR / "settings.json"


def ensure_directories():
    """Create application storage directories."""
    CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    LOG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
