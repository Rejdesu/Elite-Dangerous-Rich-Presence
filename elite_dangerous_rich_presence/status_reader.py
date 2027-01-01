"""Read Odyssey on-foot telemetry without treating it as a journal history."""

import json
from pathlib import Path

from elite_dangerous_rich_presence.util import iso_to_unix

ON_FOOT = 1 << 0
ON_FOOT_IN_STATION = 1 << 3
ON_FOOT_ON_PLANET = 1 << 4
ON_FOOT_IN_HANGAR = 1 << 13
ON_FOOT_SOCIAL_SPACE = 1 << 14
MAX_STATUS_BYTES = 64 * 1024


def status_timestamp(event):
    """Return a validated UTC timestamp, or None for incomplete telemetry."""
    try:
        return iso_to_unix(event["timestamp"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def read_status(path: Path):
    """A missing, partially written or legacy status file is not an error."""
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_STATUS_BYTES + 1)
        if len(raw) > MAX_STATUS_BYTES:
            return None
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get("event") != "Status":
            return None
        flags = data.get("Flags2")
        if type(flags) is not int or not 0 <= flags < 2**64:
            return None
        if status_timestamp(data) is None:
            return None
        return {"event": "Status", "timestamp": data["timestamp"], "Flags2": flags}
    except (OSError, ValueError, UnicodeError, RecursionError):
        return None


class StatusReader:
    """Emit changed snapshots only; reset deduplication on journal transitions."""

    def __init__(self):
        self.previous = None

    def reset(self):
        self.previous = None

    def poll(self, path: Path):
        event = read_status(path)
        if event is None or event == self.previous:
            return None
        self.previous = event
        return event
