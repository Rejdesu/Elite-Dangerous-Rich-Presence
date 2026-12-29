from typing import Hashable

from elite_dangerous_rich_presence.settings_config import TimerMode
from elite_dangerous_rich_presence.util import iso_to_unix


class ActivityTimer:
    """Track independent session and activity timestamps."""

    def __init__(self):
        self.session_start: int | None = None
        self.activity_start: int | None = None
        self.current_activity: Hashable | None = None

    def reset(self):
        """Clear all tracked timestamps and activity."""

        self.session_start = None
        self.activity_start = None
        self.current_activity = None

    def start_session(
        self,
        timestamp: str,
        activity: Hashable,
    ):
        """Start a new session and its initial activity."""

        start = iso_to_unix(timestamp)

        self.session_start = start
        self.activity_start = start
        self.current_activity = activity

    def update_activity(
        self,
        timestamp: str,
        activity: Hashable,
    ):
        """Reset the activity timer only when activity changes."""

        if self.session_start is None:
            self.start_session(timestamp, activity)
            return

        if activity == self.current_activity:
            return

        start = iso_to_unix(timestamp)

        self.current_activity = activity
        self.activity_start = start

    def get_start(self, mode: TimerMode) -> str | None:
        """Return the timestamp for the selected timer mode."""

        if mode == "session":
            start = self.session_start
        elif mode == "activity":
            start = self.activity_start
        else:
            raise ValueError(f"Unsupported timer mode: {mode}")

        return str(start) if start is not None else None
