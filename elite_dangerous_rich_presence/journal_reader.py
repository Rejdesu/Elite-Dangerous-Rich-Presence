import asyncio
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from loguru import logger

from elite_dangerous_rich_presence.linux_processes import (
    launcher_active,
    game_active,
    get_creation_time,
)
from elite_dangerous_rich_presence.settings_config import settings
from elite_dangerous_rich_presence.util import cancelable, now_as_iso
from elite_dangerous_rich_presence.status_reader import StatusReader


def now_with_timezone():
    return datetime.now(timezone.utc).astimezone()


def local_timezone():
    return now_with_timezone().tzinfo


@dataclass
class JournalFile:
    path: Path
    timestamp: datetime
    part: int


class JournalReader:
    queue: asyncio.Queue

    def __init__(self, queue: asyncio.Queue) -> None:
        self.queue = queue
        self.file: JournalFile | None = None
        self.continuation = False
        self.status_reader = StatusReader()

    @staticmethod
    def parse_journal(entry: Path) -> JournalFile | None:
        """Read journal metadata from its filename and header."""
        match = re.fullmatch(
            r"Journal\.(\d{4}-\d{2}-\d{2}T\d{6}|\d{12})\.(\d+)\.log",
            entry.name,
        )

        if match is None:
            return None

        _, part = match.groups()

        try:
            with entry.open(encoding="utf-8") as journal:
                header = json.loads(journal.readline())

            if header.get("event") != "Fileheader":
                return None

            timestamp = datetime.fromisoformat(
                header["timestamp"].replace("Z", "+00:00")
            )

            if timestamp.tzinfo is None:
                return None

            return JournalFile(entry, timestamp, int(part))

        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None

    async def get_journal_file(self) -> bool:
        """Locate the next journal belonging to the running game."""
        creation_time = get_creation_time()

        while game_active():
            journal_path = settings.general.journal_path

            if journal_path is None or not journal_path.is_dir():
                await asyncio.sleep(2)
                continue

            candidates = []

            for entry in journal_path.glob("Journal.*.log"):
                if not entry.is_file():
                    continue

                journal = self.parse_journal(entry)

                if journal is None:
                    continue

                if journal.timestamp < creation_time - timedelta(seconds=2):
                    continue

                if self.file is not None:
                    if journal.path == self.file.path:
                        continue

                    if (journal.timestamp, journal.part) <= (
                        self.file.timestamp,
                        self.file.part,
                    ):
                        continue

                candidates.append(journal)

            if candidates:
                self.file = min(
                    candidates,
                    key=lambda journal: (
                        journal.timestamp,
                        journal.part,
                    ),
                )

                logger.debug("Selected journal: {}", self.file.path)
                return True

            await asyncio.sleep(1)

        return False

    async def read(self) -> str:
        """Read journal events while Elite Dangerous is running."""
        if self.file is None:
            return "Unavailable"

        logger.debug("Reading {}", self.file.path)

        try:
            with self.file.path.open(encoding="utf-8") as journal:
                next_status_poll = 0.0
                loop = asyncio.get_running_loop()
                while True:
                    position = journal.tell()
                    line = journal.readline()

                    if not line or not line.endswith("\n"):
                        journal.seek(position)

                        if not game_active():
                            return "GameClosed"

                        # Read the latest snapshot only after replaying complete
                        # journal lines, so old events cannot overwrite it.
                        if line == "" and loop.time() >= next_status_poll:
                            next_status_poll = loop.time() + 0.5
                            status = self.status_reader.poll(
                                self.file.path.parent / "Status.json"
                            )
                            if status is not None:
                                await self.queue.put(status)
                        await asyncio.sleep(0.1)
                        continue

                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        logger.warning("Skipping malformed journal event")
                        continue

                    if not isinstance(event, dict) or "event" not in event:
                        continue

                    if self.continuation and event["event"] == "Fileheader":
                        logger.debug("Continuation header skipped")
                        continue

                    if event["event"] in {
                        "Fileheader",
                        "LoadGame",
                        "Location",
                        "Disembark",
                        "Embark",
                        "DropShipDeployed",
                        "DropShipDeploy",
                    }:
                        self.status_reader.reset()
                    await self.queue.put(event)

                    if event["event"] in {"Shutdown", "Continued"}:
                        return event["event"]

        except OSError as error:
            logger.error("Unable to read journal: {}", error)
            return "ReadError"

    async def emit_shutdown(self):
        """Clear activity when no normal shutdown event is available."""
        await self.queue.put(
            {
                "event": "Shutdown",
                "timestamp": now_as_iso(),
            }
        )

    @cancelable
    async def watch(self):
        logger.debug("Waiting for Elite or Launcher")

        while True:
            if game_active():
                logger.debug("Elite open")

                self.file = None
                self.continuation = False
                self.status_reader.reset()
                shutdown_received = False

                while game_active():
                    if not await self.get_journal_file():
                        break

                    result = await self.read()

                    if result == "Continued":
                        self.continuation = True
                        continue

                    if result == "Shutdown":
                        shutdown_received = True

                    break

                if not shutdown_received:
                    await self.emit_shutdown()

                await self.queue.join()

                while game_active():
                    await asyncio.sleep(1)

            elif launcher_active():
                logger.debug("Launcher open")

                await self.queue.put(
                    {
                        "event": "Launcher",
                        "timestamp": now_as_iso(),
                    }
                )

                while not game_active() and launcher_active():
                    await asyncio.sleep(1)

                if not game_active():
                    logger.debug("Launcher closed")

                    await self.queue.put(
                        {
                            "event": "LauncherClosed",
                            "timestamp": now_as_iso(),
                        }
                    )

            else:
                await asyncio.sleep(1)
