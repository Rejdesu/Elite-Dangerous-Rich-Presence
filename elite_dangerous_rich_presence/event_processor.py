from enum import Enum, auto
from typing import Any

from loguru import logger

from elite_dangerous_rich_presence.asset_manager import AssetManager
from elite_dangerous_rich_presence.party_tracking import PartyTracker
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.util import iso_to_unix
from elite_dangerous_rich_presence.status_reader import (
    ON_FOOT,
    ON_FOOT_IN_HANGAR,
    ON_FOOT_IN_STATION,
    ON_FOOT_ON_PLANET,
    ON_FOOT_SOCIAL_SPACE,
    status_timestamp,
)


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
    ON_FOOT_CONCOURSE = auto()
    ON_FOOT_HANGAR = auto()


ON_FOOT_STATES = {
    Status.ON_FOOT_STATION,
    Status.ON_FOOT_PLANET,
    Status.ON_FOOT_CONCOURSE,
    Status.ON_FOOT_HANGAR,
}


class EventProcessor:
    starsystem: str = "Launcher"
    body: str | None = None
    status: Status = Status.LAUNCHER
    taxi: bool = False
    game_mode: str | None = None
    cmdr: str | None = None
    power: str | None = None
    ship: str | None = None
    suit: str | None = None
    srv: str | None = None
    multicrew_mode: str | None = None
    multicrew_size: int = 0
    secs_elapsed: int = 0
    legacy: bool = False

    def __init__(self, assets=None):
        self.assets = assets if assets is not None else AssetManager()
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
        self.suit = None
        self.srv = None
        self._status_floor = None
        self._last_status_timestamp = None
        self._loadgame_candidate = None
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

        if event.get("event") == "Status":
            self.apply_status(event)
            return

        self.party.process(event)
        if event.get("event") in {
            "LoadGame",
            "Location",
            "Disembark",
            "Embark",
            "DropShipDeploy",
            "DropShipDeployed",
        }:
            if (timestamp := status_timestamp(event)) is not None:
                self._status_floor = timestamp
            self._last_status_timestamp = None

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
                self._status_floor = status_timestamp(event)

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

                if self._is_suit(ship):
                    self.suit = ship
                    self._loadgame_candidate = None
                elif ship == "adder_taxi":
                    self.taxi = True
                    self._loadgame_candidate = None
                elif self.assets.active.is_srv(ship):
                    self.srv = ship
                    self._loadgame_candidate = None
                else:
                    self.ship = ship
                    self._loadgame_candidate = ship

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
                **data,
            }:
                docked = data.get("Docked") is True
                self.starsystem = starsystem
                self.body = None

                if body := data.get("Body"):
                    self.body = body.replace(starsystem, "")

                    if data.get("BodyType") == "Station":
                        self.body = f"@ {self.body}"

                self.taxi = data.get("Taxi") is True

                if "Multicrew" in data and data["Multicrew"] is True:
                    self.multicrew_mode = "Multicrew"

                if data.get("OnFoot") is True:
                    self.taxi = False
                    if data.get("StationName") or data.get("BodyType") == "Station":
                        self.status = Status.ON_FOOT_STATION
                        if station := data.get("StationName") or data.get("Body"):
                            self.body = f"@ {station}"
                    elif data.get("BodyType") == "Planet":
                        self.status = Status.ON_FOOT_PLANET
                    else:
                        self.status = Status.ON_FOOT_STATION
                elif docked:
                    self.status = Status.DOCKED
                    if station := data.get("StationName"):
                        self.body = f"@ {station}"
                elif data.get("InSRV") is True:
                    self.status = Status.SRV
                    self.reconcile_vessel()
                else:
                    self.status = Status.NORMAL_SPACE

            # In-game events

            # Any time entering the ship
            case {
                "event": "Loadout",
                "Ship": ship,
            }:
                if not self.taxi:
                    self.ship = ship.lower()
                    self._loadgame_candidate = None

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
            }:
                self.status = Status.DOCKED
                self.taxi = event.get("Taxi") is True
                if station := event.get("StationName"):
                    self.body = f"@ {station}"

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
            }:
                self.status = Status.LANDED
                self.taxi = event.get("Taxi") is True

            # SRV
            case {
                "event": "LaunchSRV",
                "PlayerControlled": True,
                "SRVType": srv,
            }:
                self.status = Status.SRV
                self.srv = srv.lower()
                self._loadgame_candidate = None

            case {
                "event": "Embark",
                "OnPlanet": True,
                "SRV": True,
            }:
                self.status = Status.SRV
                self.taxi = False

            # On foot
            case {"event": "SuitLoadout", "SuitName": suit}:
                self.suit = suit.lower()

            # On foot - Station
            case {
                "event": "Disembark",
                "OnStation": True,
            }:
                self.status = Status.ON_FOOT_STATION
                if station := event.get("StationName"):
                    self.body = f"@ {station}"
                self.taxi = False

            case (
                {"event": "DropShipDeployed", "OnStation": True}
                | {"event": "DropShipDeploy", "OnStation": True}
            ):
                self.status = Status.ON_FOOT_STATION
                self.taxi = False

            # On foot - Planet
            case {
                "event": "Disembark",
                "OnPlanet": True,
            }:
                self.status = Status.ON_FOOT_PLANET
                if body := event.get("Body"):
                    self.body = body.replace(self.starsystem, "")
                self.taxi = False

            case (
                {"event": "DropShipDeployed", "OnPlanet": True}
                | {"event": "DropShipDeploy", "OnPlanet": True}
            ):
                self.status = Status.ON_FOOT_PLANET
                self.taxi = False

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

    def _is_suit(self, identifier):
        return (
            identifier in {"suit", "onfoot"}
            or identifier in self.assets.active.vessels["SUITS"]
            or identifier.startswith(
                ("utilitysuit", "explorationsuit", "tacticalsuit", "flightsuit")
            )
        )

    def apply_status(self, event):
        """Refine journal-confirmed on-foot context, never infer hangar from docking."""
        if self.legacy or self.awaiting_rebuy or self.status not in ON_FOOT_STATES:
            return
        timestamp = status_timestamp(event)
        flags = event.get("Flags2")
        if (
            timestamp is None
            or type(flags) is not int
            or not 0 <= flags < 2**64
            or (self._status_floor is not None and timestamp < self._status_floor)
            or (
                self._last_status_timestamp is not None
                and timestamp < self._last_status_timestamp
            )
        ):
            return
        self._last_status_timestamp = timestamp
        if not flags & ON_FOOT:
            # Embark and other journal transitions own the vehicle state.
            return
        # Hangars can also report the broader social space flag.
        if flags & ON_FOOT_IN_HANGAR:
            self.status = Status.ON_FOOT_HANGAR
        elif flags & ON_FOOT_SOCIAL_SPACE:
            self.status = Status.ON_FOOT_CONCOURSE
        elif flags & ON_FOOT_IN_STATION:
            self.status = Status.ON_FOOT_STATION
        elif flags & ON_FOOT_ON_PLANET:
            self.status = Status.ON_FOOT_PLANET
        elif self.status in {Status.ON_FOOT_CONCOURSE, Status.ON_FOOT_HANGAR}:
            self.status = Status.ON_FOOT_STATION

    def reconcile_vessel(self):
        """Repair an ambiguous LoadGame identifier after category data arrives."""
        candidate = self._loadgame_candidate
        if (
            candidate
            and self.ship == candidate
            and self.assets.active.is_srv(candidate)
        ):
            self.srv = candidate
            self.ship = None
            self._loadgame_candidate = None

    def rpc_dict(self) -> dict[str, Any]:
        state: list[str] = []
        details: str | None = None
        start: str | None = None
        large_text: list[str] = []
        snapshot = self.assets.active
        large_image = snapshot.image_url()
        party_id = None
        party_size = None

        conf = settings.rich_presence

        if self.status is Status.SRV:
            vessel = self.srv
        elif self.status in {
            Status.ON_FOOT_PLANET,
            Status.ON_FOOT_CONCOURSE,
            Status.ON_FOOT_STATION,
        }:
            vessel = self.suit
        elif self.taxi:
            vessel = "adder_taxi"
        else:
            vessel = self.ship
        definition = snapshot.vessel(vessel)
        vessel_name = definition["name"] if definition else None

        if conf.location:
            details = self.starsystem

            if self.body and self.body.strip():
                details = f"{details} {self.body.strip()}"

        if conf.activity:
            activities = {
                Status.REBUY: "Rebuy Screen",
                Status.RESPAWNING: "Respawning",
                Status.DOCKED: "Docked",
                Status.NORMAL_SPACE: "In Normal Space",
                Status.SUPERCRUISE: "In Supercruise",
                Status.LANDED: "Landed",
                Status.SRV: f"Driving {vessel_name or 'SRV'}",
                Status.ON_FOOT_PLANET: "On Foot",
                Status.ON_FOOT_CONCOURSE: "In Concourse",
                Status.ON_FOOT_HANGAR: "In Hangar",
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
            activity_image = {
                Status.ON_FOOT_PLANET: "on_foot.webp",
                Status.ON_FOOT_CONCOURSE: "concourse.webp",
            }.get(self.status)
            if activity_image:
                large_image = snapshot.activity_image_url(activity_image)
            else:
                large_image = snapshot.image_url(vessel)

        return {
            "state": " - ".join(state) or None,
            "details": details,
            "start": start,
            "large_text": " - ".join(large_text) or None,
            "large_image": large_image,
            "party_id": party_id,
            "party_size": party_size,
        }
