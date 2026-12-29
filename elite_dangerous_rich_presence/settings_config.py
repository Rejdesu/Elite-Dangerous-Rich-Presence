import os
from functools import wraps
from pathlib import Path
from typing import Literal

from loguru import logger
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    TypeAdapter,
    ValidationError,
    model_validator,
    validator,
)
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

from elite_dangerous_rich_presence.app_paths import SETTINGS_FILE
from elite_dangerous_rich_presence.config_storage import atomic_write
from elite_dangerous_rich_presence.config_recovery import (
    load_configuration,
    backup_invalid_configuration,
)
from elite_dangerous_rich_presence.util import LaunchMode
from elite_dangerous_rich_presence.linux_paths import find_journal_path


LEGACY_SETTINGS_FILE = Path("settings.json")
DEFAULT_JOURNAL_PATH = find_journal_path()

TimerMode = Literal["session", "activity"]
HTTP_URL_ADAPTER = TypeAdapter(HttpUrl)


def migrate_legacy_settings() -> None:
    """Preserve settings from older installations."""
    if SETTINGS_FILE.exists():
        return

    if not LEGACY_SETTINGS_FILE.is_file():
        return

    content = LEGACY_SETTINGS_FILE.read_text(encoding="utf-8")

    atomic_write(SETTINGS_FILE, content)

    logger.info("Migrated legacy settings to {}", SETTINGS_FILE)


def write_settings_json(settings: BaseSettings) -> None:
    """Save settings using atomic file replacement."""
    atomic_write(
        SETTINGS_FILE,
        settings.model_dump_json(indent=4) + "\n",
    )


class GeneralSettings(BaseModel):
    auto_tray: bool = False
    auto_close: bool = False
    check_updates: bool = True
    journal_path: Path | None = DEFAULT_JOURNAL_PATH
    log_level: Literal["Debug", "Info", "Warning", "Error"] = "Info"

    @validator("journal_path")
    def path_exists(cls, v: str | Path | None) -> Path | None:
        if v is None:
            return None

        path = Path(os.path.expandvars(v)).expanduser()

        if not path.exists():
            raise ValueError("Journal Path: Path does not exist")
        if not path.is_dir():
            raise ValueError("Journal Path: Path is not a directory")

        return path

    model_config = ConfigDict(
        validate_assignment=True,
    )


class ButtonSettings(BaseModel):
    enabled: bool = False
    label: str = Field(default="", max_length=32)
    url: str = Field(default="", max_length=512)

    model_config = ConfigDict(
        frozen=True,
        str_strip_whitespace=True,
    )

    @model_validator(mode="after")
    def validate_button(self):
        if self.url:
            HTTP_URL_ADAPTER.validate_python(self.url)

        if self.enabled:
            if not self.label:
                raise ValueError("Button label cannot be empty")

            if not self.url:
                raise ValueError("Button URL cannot be empty")

        return self

    def to_rpc(self) -> dict[str, str] | None:
        """Return Discord-compatible button data."""

        if not self.enabled:
            return None

        return {
            "label": self.label,
            "url": self.url,
        }


class RichPrensenceSettings(BaseModel):
    cmdr: bool = True
    power: bool = True
    location: bool = True
    activity: bool = True
    gamemode: bool = True
    multicrew_mode: bool = True
    party_size: bool = True
    timer_mode: TimerMode = "activity"
    ship_icon: bool = True
    ship_text: bool = True

    button_1: ButtonSettings = Field(
        default_factory=ButtonSettings
    )
    button_2: ButtonSettings = Field(
        default_factory=ButtonSettings
    )

    model_config = ConfigDict(
        validate_assignment=True,
    )

    @model_validator(mode="before")
    @classmethod
    def migrate_legacy_preferences(cls, data):
        if isinstance(data, dict):
            data = dict(data)

            data.pop("time_elapsed", None)

            if "multicrew_size" in data:
                data.setdefault("party_size", data["multicrew_size"])
                data.pop("multicrew_size")

            if data.get("timer_mode") == "off":
                data["timer_mode"] = "activity"

        return data

    @property
    def time_elapsed(self) -> bool:
        return True

    def get_buttons(self) -> list[dict[str, str]] | None:
        """Return enabled buttons in display order."""

        buttons = []

        for button in (self.button_1, self.button_2):
            if payload := button.to_rpc():
                buttons.append(payload)

        return buttons or None


class EliteDangerousSettings(BaseModel):
    arguments: str = ""
    auto_launch: bool = False
    launch_mode: LaunchMode = LaunchMode.EXECUTABLE
    path: str | Path = ""

    @validator("path")
    def path_valid(cls, v: str | Path, values) -> str | Path:
        if v == "" or values.get("launch_mode") is not LaunchMode.EXECUTABLE:
            return v

        path = Path(os.path.expandvars(v)).expanduser()

        if not path.exists():
            raise ValueError("Elite Dangerous Path: Path does not exist")
        if not path.is_file():
            raise ValueError("Elite Dangerous Path: Path is not a valid file")

        return path

    @validator("launch_mode", pre=True)
    def launch_mode_validator(cls, v: int | LaunchMode) -> int:
        if isinstance(v, LaunchMode):
            return v.value
        return v

    model_config = ConfigDict(
        validate_assignment=True,
    )


class Settings(BaseSettings):
    general: GeneralSettings = Field(
        default_factory=GeneralSettings
    )
    rich_presence: RichPrensenceSettings = Field(
        default_factory=RichPrensenceSettings
    )
    elite_dangerous: EliteDangerousSettings = Field(
        default_factory=EliteDangerousSettings
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: BaseSettings,
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (init_settings,)


def load_settings() -> Settings:
    """Load settings and recover invalid configurations."""
    migrate_legacy_settings()

    try:
        data = load_configuration(SETTINGS_FILE)
        loaded = Settings(**data)

    except (ValueError, ValidationError) as error:
        logger.warning(
            "Invalid configuration detected: {}",
            type(error).__name__,
        )

        if SETTINGS_FILE.is_file():
            backup_invalid_configuration(SETTINGS_FILE)

        loaded = Settings()

    write_settings_json(loaded)

    return loaded


settings = load_settings()


def save_afterwards(func):
    @wraps(func)
    async def save_settings(*args, **kwargs):
        await func(*args, **kwargs)
        write_settings_json(settings)
        logger.debug("Settings saved")

    return save_settings