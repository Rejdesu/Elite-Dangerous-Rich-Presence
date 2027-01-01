import json
from enum import Enum, auto
from pathlib import Path
from typing import Any

from loguru import logger

from elite_dangerous_rich_presence.party_tracking import PartyTracker
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.util import iso_to_unix


ASSET_BASE_URL = (
    "https://raw.githubusercontent.com/"
    "Rejdesu/Elite-Dangerous-Rich-Presence-Linux/7dd6da5f0b48a2f61aeb03e72038b9b7b7c1490e/assets"
)

DEFAULT_IMAGE = f"{ASSET_BASE_URL}/logo_large.png"
VESSELS_FILE = Path(__file__).with_name("vessels.json")

try:
    with VESSELS_FILE.open(encoding="utf-8") as file:
        data = json.load(file)

    SHIPS = data["SHIPS"]
    SUITS = data["SUITS"]
    SRVS = data["SRVS"]

    logger.debug("Loaded local vessel data")

except (OSError, ValueError, KeyError, TypeError) as error:
    logger.error("Failed to load vessel data: {}", error)

    SHIPS = {}
    SUITS = {}
    SRVS = {}

VESSELS = SHIPS | SUITS | SRVS


def get_vessel_name(identifier: str | None) -> str | None:
    """Return the display name of a known vessel."""
    if not identifier:
        return None

    vessel = VESSELS.get(identifier.lower())

    if vessel is None:
        return None

    return vessel.get("name")


def get_vessel_image(identifier: str | None) -> str:
    """Return a hosted vessel image or the default logo."""
    if not identifier:
        return DEFAULT_IMAGE

    vessel = VESSELS.get(identifier.lower())

    if vessel is None:
        return DEFAULT_IMAGE

    image = vessel.get("image")

    if not image:
        return DEFAULT_IMAGE

    return f"{ASSET_BASE_URL}/ships/{image}"


class Status(Enum):
    LAUNCHER = auto()
    MAIN_MENU = auto()
    REBUY = auto()
    RESPAWNING = auto()
    DOCKED = auto()
    NORMAL_SPACE = auto()
    SUPERCRUISE = auto()
    LANDED = auto()
    SRV = auto()
    ON_FOOT_STATION = auto()
    ON_FOOT_PLANET = auto()


class EventProcessor:
    starsystem: str = "Launcher"
    body: str | None = None
    status: Status = Status.LAUNCHER
    taxi: bool = False
    game_mode: str | None = None
    cmdr: str | None = None
    power: str | None = None
    ship: str | None = None
    srv: str | None = None
    multicrew_mode: str | None = None
    multicrew_size: int = 0
    secs_elapsed: int = 0
    legacy: bool = False

    def __init__(self):
        self.party = PartyTracker()
        self.reset_state()

    def reset_state(self):
        self.awaiting_rebuy = False
        self.starsystem = "Launcher"
        self.body = None
        self.status = Status.LAUNCHER
        self.taxi = False
        self.game_mode = None
        self.cmdr = None
        self.power = None
        self.ship = None
        self.srv = None
        self.multicrew_mode = None
        self.multicrew_size = 0
        self.legacy = False

    async def __call__(self, event: dict[str, Any]):
        # The rebuy screen uses the main menu music without ending the session.
        if (
            self.awaiting_rebuy
            and event.get("event") == "Music"
            and event.get("MusicTrack") == "MainMenu"
        ):
            return

        self.party.process(event)

        match event:
            # Startup and shutdown events

            # First entry in journal
            case {
                "event": "Fileheader",
                "timestamp": timestamp,
                "gameversion": game_version,
                "build": build,
            }:
                logger.info(
                    "Elite Dangerous - Version: {version}, "
                    "Build: {build} - {timestamp}",
                    version=game_version,
                    build=build,
                    timestamp=timestamp,
                )

                self.reset_state()

                if game_version.startswith("3.8"):
                    self.legacy = True
                    logger.debug("Legacy Mode")

                self.status = Status.MAIN_MENU
                self.starsystem = "Main Menu"
                self.secs_elapsed = iso_to_unix(timestamp)

            case {"event": "Music", "MusicTrack": "MainMenu"}:
                legacy = self.legacy
                self.reset_state()
                self.legacy = legacy
                self.status = Status.MAIN_MENU
                self.starsystem = "Main Menu"

            case (
                {"event": "Shutdown", "timestamp": timestamp}
                | {"event": "Launcher", "timestamp": timestamp}
            ):
                self.reset_state()
                self.secs_elapsed = iso_to_unix(timestamp)

            case {
                "event": "LoadGame",
                "Commander": cmdr,
                "Ship": ship,
                "GameMode": gamemode,
            }:
                ship = ship.lower()

                if ship in SRVS:
                    self.srv = ship
                else:
                    self.ship = ship

                self.cmdr = cmdr
                self.game_mode = gamemode
                self.awaiting_rebuy = event.get("StartDead") is True

                if self.awaiting_rebuy:
                    self.status = Status.REBUY
                elif self.status in {Status.REBUY, Status.RESPAWNING}:
                    self.status = Status.MAIN_MENU

            case {"event": "Died"}:
                self.awaiting_rebuy = True
                self.status = Status.REBUY

            case {"event": "Resurrect"} if self.awaiting_rebuy:
                self.awaiting_rebuy = False
                self.status = Status.RESPAWNING

            case {
                "event": "Powerplay",
                "Power": power,
            }:
                self.power = power

            case {
                "event": "Location",
                "StarSystem": starsystem,
                "Docked": docked,
                **data,
            }:
                self.starsystem = starsystem

                if body := data.get("Body"):
                    self.body = body.replace(starsystem, "")

                    if data.get("BodyType") == "Station":
                        self.body = f"@ {self.body}"

                if "Taxi" in data and data["Taxi"] is True:
                    self.taxi = True
                    self.ship = "adder_taxi"

                if "Multicrew" in data and data["Multicrew"] is True:
                    self.multicrew_mode = "Multicrew"

                if docked:
                    self.status = Status.DOCKED
                    self.body = f"@ {data['StationName']}"
                elif "InSRV" in data:
                    self.status = Status.SRV
                elif "OnFoot" in data:
                    if data["BodyType"] == "Planet":
                        self.status = Status.ON_FOOT_PLANET
                    else:
                        self.status = Status.ON_FOOT_STATION
                        self.body = f"@ {data['Body']}"
                else:
                    self.status = Status.NORMAL_SPACE

            # In-game events

            # Any time entering the ship
            case {
                "event": "Loadout",
                "Ship": ship,
            }:
                self.ship = ship.lower()

            # Docked
            case {
                "event": "Docked",
                "StationName": station,
            }:
                self.status = Status.DOCKED
                self.body = f"@ {station}"

            case {
                "event": "Embark",
                "OnStation": True,
                "StationName": station,
                "Taxi": taxi,
            }:
                self.status = Status.DOCKED
                self.taxi = taxi
                self.body = f"@ {station}"

                if taxi:
                    self.ship = "adder_taxi"

            # Supercruise
            case {
                "event": "SupercruiseEntry",
            }:
                self.status = Status.SUPERCRUISE
                self.body = None

            case {
                "event": "FSDJump",
                "StarSystem": starsystem,
            }:
                self.status = Status.SUPERCRUISE
                self.starsystem = starsystem
                self.body = None

            # Supercruise - Near body
            case {
                "event": "ApproachBody",
                "Body": body,
            }:
                self.body = body.replace(self.starsystem, "")

            case {
                "event": "LeaveBody",
            }:
                self.body = None

            # Normal space
            case {"event": "Undocked"}:
                self.status = Status.NORMAL_SPACE

            case {
                "event": "SupercruiseExit",
                "Body": body,
                "BodyType": body_type,
            }:
                self.status = Status.NORMAL_SPACE

                body = body.replace(self.starsystem, "")
                self.body = body

                if body_type == "Station":
                    self.body = f"@ {body}"

            case {
                "event": "Liftoff",
                "PlayerControlled": True,
            }:
                self.status = Status.NORMAL_SPACE

            # Landed
            case {
                "event": "Touchdown",
                "PlayerControlled": True,
                "OnPlanet": True,
            }:
                self.status = Status.LANDED

            case {"event": "DockSRV"}:
                self.status = Status.LANDED
                self.srv = None
                # Ship handled by Loadout event

            case {
                "event": "Embark",
                "OnPlanet": True,
                "SRV": False,
                "Taxi": taxi,
            }:
                self.status = Status.LANDED
                self.taxi = taxi

                if taxi:
                    self.ship = "adder_taxi"

            # SRV
            case {
                "event": "LaunchSRV",
                "PlayerControlled": True,
                "SRVType": srv,
            }:
                self.status = Status.SRV
                self.srv = srv.lower()

            case {
                "event": "Embark",
                "OnPlanet": True,
                "SRV": True,
            }:
                self.status = Status.SRV

            # On foot
            case {"event": "SuitLoadout", "SuitName": suit}:
                self.ship = suit.lower()

            # On foot - Station
            case {
                "event": "Disembark",
                "OnStation": True,
                "Taxi": taxi,
            }:
                self.status = Status.ON_FOOT_STATION

                if taxi:
                    self.taxi = False

            case {
                "event": "DropShipDeployed",
                "OnStation": True,
            }:
                self.status = Status.ON_FOOT_STATION

            # On foot - Planet
            case {
                "event": "Disembark",
                "OnPlanet": True,
                "Taxi": taxi,
            }:
                self.status = Status.ON_FOOT_PLANET

                if taxi:
                    self.taxi = False

                # Ship handled by SuitLoadout

            case {
                "event": "DropShipDeploy",
                "OnPlanet": True,
            }:
                self.status = Status.ON_FOOT_PLANET

            # Wing
            case {"event": "WingJoin"} | {"event": "WingAdd"}:
                self.multicrew_mode = "Wing"

            case {"event": "WingLeave"}:
                self.multicrew_mode = None

            # Multicrew
            case {"event": "EndCrewSession"} | {"event": "QuitACrew"}:
                self.multicrew_mode = None
                self.multicrew_size = 0

            case {"event": "JoinACrew"}:
                self.multicrew_mode = "Multicrew"

            # Powerplay
            case (
                {
                    "event": "PowerplayJoin",
                    "Power": power,
                }
                | {
                    "event": "PowerplayDefect",
                    "ToPower": power,
                }
            ):
                self.power = power

            case {"event": "PowerplayLeave"}:
                self.power = None

            # Various
            case {"event": "CarrierJump", "StarSystem": starsystem}:
                self.starsystem = starsystem

    def rpc_dict(self) -> dict[str, Any]:
        state: list[str] = []
        details: str | None = None
        start: str | None = None
        large_text: list[str] = []
        large_image = DEFAULT_IMAGE
        party_id = None
        party_size = None

        conf = settings.rich_presence

        vessel = self.srv if self.status is Status.SRV else self.ship
        vessel_name = get_vessel_name(vessel)

        if conf.location:
            details = self.starsystem

            if self.body and self.body.strip():
                details = f"{details} {self.body.strip()}"

        if conf.activity:
            activities = {
                Status.REBUY: "Rebuy Screen",
                Status.RESPAWNING: "Respawning",
                Status.DOCKED: "Docked",
                Status.NORMAL_SPACE: "Normal Space",
                Status.SUPERCRUISE: "Supercruise",
                Status.LANDED: "Landed",
                Status.SRV: f"Driving {vessel_name or 'SRV'}",
                Status.ON_FOOT_STATION: "On Station",
                Status.ON_FOOT_PLANET: "On Planet",
            }

            if activity := activities.get(self.status):
                state.append(activity)

        mode = self.party.get_mode()

        if mode == "Multicrew":
            if conf.multicrew_mode:
                state.append(mode)
            elif conf.gamemode and self.game_mode:
                state.append("Private" if self.game_mode == "Group" else self.game_mode)
        elif conf.gamemode and mode:
            state.append(mode)

        if conf.party_size:
            party_size = self.party.get_size()

            if party_size is not None:
                party_id = self.party.party_id

        if conf.cmdr and self.cmdr:
            large_text.append(f"CMDR {self.cmdr}")

        if conf.ship_text and vessel_name:
            large_text.append(vessel_name)

        if conf.power and self.power:
            large_text.append(self.power)

        if conf.time_elapsed and self.secs_elapsed:
            start = str(self.secs_elapsed)

        if conf.ship_icon:
            large_image = get_vessel_image(vessel)

        return {
            "state": " - ".join(state) or None,
            "details": details,
            "start": start,
            "large_text": " - ".join(large_text) or None,
            "large_image": large_image,
            "party_id": party_id,
            "party_size": party_size,
        }
