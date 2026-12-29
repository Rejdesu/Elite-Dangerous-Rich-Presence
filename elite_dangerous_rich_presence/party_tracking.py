from uuid import uuid4


class PartyTracker:
    """Track game mode, wing membership and multicrew membership."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.game_mode: str | None = None
        self.wing_members: set[str] = set()
        self.crew_members: set[str] = set()
        self.in_crew = False
        self.party_id = str(uuid4())

    @staticmethod
    def normalize_name(name) -> str:
        if not isinstance(name, str):
            return ""

        return name.strip().casefold()

    def process(self, event: dict):
        name = event.get("event")

        match name:
            case "Launcher" | "Fileheader" | "Shutdown" | "LauncherClosed":
                self.reset()

            case "Music":
                if event.get("MusicTrack") == "MainMenu":
                    self.reset()

            case "LoadGame":
                self.reset()
                self.game_mode = event.get("GameMode")

            case "WingJoin":
                self.wing_members = {
                    member
                    for value in event.get("Others", [])
                    if (member := self.normalize_name(value))
                }

            case "WingAdd":
                member = self.normalize_name(event.get("Name"))

                if member:
                    self.wing_members.add(member)

            case "WingLeave":
                self.wing_members.clear()

            case "JoinACrew":
                self.in_crew = True
                self.crew_members.clear()

                captain = self.normalize_name(event.get("Captain"))

                if captain:
                    self.crew_members.add(captain)

            case "CrewMemberJoins":
                self.in_crew = True

                member = self.normalize_name(event.get("Crew"))

                if member:
                    self.crew_members.add(member)

            case "CrewMemberQuits" | "KickCrewMember":
                member = self.normalize_name(event.get("Crew"))
                self.crew_members.discard(member)

            case "QuitACrew" | "EndCrewSession":
                self.in_crew = False
                self.crew_members.clear()

            case "Location":
                if event.get("Multicrew") is True:
                    self.in_crew = True

    def get_mode(self) -> str | None:
        if self.in_crew:
            return "Multicrew"

        modes = {
            "Solo": "Solo",
            "Open": "Open",
            "Group": "Private",
            "Private": "Private",
            "CQC": "Arena",
            "Arena": "Arena",
        }

        return modes.get(self.game_mode, self.game_mode)

    def get_size(self) -> list[int] | None:
        if self.in_crew:
            return [min(1 + len(self.crew_members), 4), 4]

        match self.get_mode():
            case "Solo":
                return [1, 1]

            case "Open" | "Private":
                return [min(1 + len(self.wing_members), 4), 4]

            case _:
                return None
