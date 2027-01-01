from elite_dangerous_rich_presence.activity_timer import ActivityTimer


ACTIVITY_EVENTS = frozenset(
    {
        "LoadGame",
        "Location",
        "Embark",
        "Disembark",
        "Docked",
        "Undocked",
        "SupercruiseEntry",
        "SupercruiseExit",
        "FSDJump",
        "CarrierJump",
        "Touchdown",
        "Liftoff",
        "LaunchSRV",
        "DockSRV",
        "DropShipDeployed",
        "DropShipDeploy",
    }
)


class ActivityTracker:
    """Determine which journal events reset the activity timer."""

    def __init__(self):
        self.timer = ActivityTimer()
        self.transition_count = 0

    def process_status(self, event: dict, status):
        """Only the backend's confirmed activity transitions reset this timer."""
        self.timer.update_activity(event["timestamp"], ("Status", status))

    def process(self, event: dict):
        name = event.get("event")
        timestamp = event.get("timestamp")

        if not timestamp:
            return

        if name in {"Shutdown", "LauncherClosed"}:
            self.timer.reset()
            self.transition_count = 0
            return

        if name in {"Launcher", "Fileheader"}:
            self.transition_count = 0
            self.timer.start_session(timestamp, name)
            return

        if name == "Music" and event.get("MusicTrack") == "MainMenu":
            self.timer.update_activity(timestamp, "MainMenu")
            return

        if name not in ACTIVITY_EVENTS:
            return

        if (
            name in {"Touchdown", "Liftoff", "LaunchSRV"}
            and event.get("PlayerControlled") is not True
        ):
            return

        self.transition_count += 1

        self.timer.update_activity(
            timestamp,
            (name, self.transition_count),
        )
