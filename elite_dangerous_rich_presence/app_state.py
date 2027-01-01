from PySide6.QtCore import QObject, Signal

from elite_dangerous_rich_presence.asset_manager import AssetManager


class AppState(QObject):
    """Share application status between the backend and interface."""

    discord_changed = Signal(bool)
    game_changed = Signal(str)
    journal_changed = Signal(bool)
    event_changed = Signal(str)
    activity_changed = Signal(object)
    assets_changed = Signal()

    def __init__(self, assets=None):
        super().__init__()

        self.assets = assets if assets is not None else AssetManager()
        self.discord_connected = False
        self.game_status = "Not running"
        self.journal_monitoring = False
        self.latest_event = ""
        self.activity = None

    def set_discord_connected(self, connected: bool):
        if self.discord_connected != connected:
            self.discord_connected = connected
            self.discord_changed.emit(connected)

    def set_game_status(self, status: str):
        if self.game_status != status:
            self.game_status = status
            self.game_changed.emit(status)

    def set_journal_monitoring(self, monitoring: bool):
        if self.journal_monitoring != monitoring:
            self.journal_monitoring = monitoring
            self.journal_changed.emit(monitoring)

    def set_latest_event(self, event: str):
        self.latest_event = event
        self.event_changed.emit(event)

    def set_activity(self, activity: dict | None):
        activity = dict(activity) if activity is not None else None

        if self.activity != activity:
            self.activity = activity
            self.activity_changed.emit(activity)
