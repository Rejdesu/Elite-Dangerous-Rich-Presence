import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from elite_dangerous_rich_presence import event_processor, journal_reader
from elite_dangerous_rich_presence.activity_tracking import ActivityTracker
from elite_dangerous_rich_presence.asset_manager import AssetManager, Snapshot
from elite_dangerous_rich_presence.event_processor import EventProcessor, Status
from elite_dangerous_rich_presence.status_reader import (
    ON_FOOT,
    ON_FOOT_IN_HANGAR,
    ON_FOOT_IN_STATION,
    ON_FOOT_ON_PLANET,
    ON_FOOT_SOCIAL_SPACE,
    StatusReader,
    read_status,
)
from elite_dangerous_rich_presence.util import iso_to_unix

BASE = "2027-01-01T00:00:00Z"
ENTERED = "2027-01-01T00:00:05Z"
LATER = "2027-01-01T00:00:10Z"
LAST = "2027-01-01T00:00:15Z"
STATION = ON_FOOT | ON_FOOT_IN_STATION
HANGAR = STATION | ON_FOOT_IN_HANGAR
CONCOURSE = STATION | ON_FOOT_SOCIAL_SPACE
PLANET = ON_FOOT | ON_FOOT_ON_PLANET


class OnFootTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.processor = EventProcessor(AssetManager(cache_dir=Path(tmp.name)))
        self.options = SimpleNamespace(
            **dict.fromkeys(
                (
                    "location",
                    "activity",
                    "multicrew_mode",
                    "party_size",
                    "cmdr",
                    "ship_text",
                    "power",
                    "ship_icon",
                    "time_elapsed",
                ),
                True,
            ),
            gamemode=False,
        )
        self.enterContext(
            patch.object(
                event_processor, "settings", SimpleNamespace(rich_presence=self.options)
            )
        )
        self.tracker = ActivityTracker()
        await self.send("Fileheader", gameversion="4.0", build="test")
        await self.send("LoadGame", Commander="Test", Ship="mandalay", GameMode="Solo")
        await self.send(
            "Location", StarSystem="Sol", Docked=True, StationName="Galileo"
        )

    async def send(self, name, timestamp=BASE, **fields):
        event = {"event": name, "timestamp": timestamp, **fields}
        previous = self.processor.status
        await self.processor(event)
        if name == "Status":
            if self.processor.status is not previous:
                self.tracker.process_status(event, self.processor.status)
        else:
            self.tracker.process(event)

    async def flags(self, flags, timestamp=LATER):
        await self.send("Status", timestamp, Flags2=flags)

    def assert_activity(self, label, image):
        data = self.processor.rpc_dict()
        self.assertEqual(data["state"], label)
        self.assertTrue(data["large_image"].endswith("/" + image), data)

    async def disembark(self):
        await self.send("Disembark", ENTERED, OnStation=True, Taxi=False)
        await self.send("SuitLoadout", ENTERED, SuitName="explorationsuit_class1")

    async def test_station_walk_and_reboard(self):
        self.assert_activity("Docked", "mandalay.webp")
        await self.flags(HANGAR)
        self.assert_activity("Docked", "mandalay.webp")
        await self.disembark()
        self.assertIs(self.processor.status, Status.ON_FOOT_STATION)
        self.assertIsNone(self.processor.rpc_dict()["state"])
        await self.flags(HANGAR)
        self.assert_activity("In Hangar", "mandalay.webp")
        await self.flags(CONCOURSE, LAST)
        self.assert_activity("In Concourse", "concourse.webp")
        await self.flags(HANGAR, LAST)
        self.assert_activity("In Hangar", "mandalay.webp")
        await self.send(
            "Embark", LAST, OnStation=True, StationName="Galileo", Taxi=False
        )
        await self.flags(CONCOURSE, LAST)
        self.assert_activity("Docked", "mandalay.webp")
        self.assertEqual(self.processor.ship, "mandalay")
        self.assertEqual(self.processor.suit, "explorationsuit_class1")

    async def test_live_station_flags_hangar_takes_priority(self):
        # Real Odyssey Status.json observations at Ray Gateway.
        # Both location bits can be set while walking in the hangar.
        await self.flags(90121)
        self.assert_activity("Docked", "mandalay.webp")
        await self.disembark()
        await self.flags(90121)
        self.assert_activity("In Hangar", "mandalay.webp")
        await self.flags(81929, LAST)
        self.assert_activity("In Concourse", "concourse.webp")
        await self.flags(90121, LAST)
        self.assert_activity("In Hangar", "mandalay.webp")
        await self.send("Embark", LAST, OnStation=True, StationName="Galileo", Taxi=False)
        await self.flags(90121, LAST)
        self.assert_activity("Docked", "mandalay.webp")

    async def test_live_station_flags_on_foot_restart(self):
        await self.send("Fileheader", gameversion="4.0", build="test")
        await self.send(
            "LoadGame", Commander="Test", Ship="explorationsuit_class1", GameMode="Solo"
        )
        await self.send(
            "Location", ENTERED, StarSystem="Sol", Docked=True, OnFoot=True,
            StationName="Galileo", BodyType="Station",
        )
        await self.flags(90121)
        self.assert_activity("In Hangar", "logo_large.png")
        await self.flags(81929, LAST)
        self.assert_activity("In Concourse", "concourse.webp")

    async def test_planet_and_srv_transitions(self):
        await self.send("Undocked")
        self.assert_activity("In Normal Space", "mandalay.webp")
        await self.send("SupercruiseEntry")
        self.assert_activity("In Supercruise", "mandalay.webp")
        await self.send("Touchdown", PlayerControlled=True, OnPlanet=True)
        self.assert_activity("Landed", "mandalay.webp")
        await self.send("Disembark", ENTERED, OnPlanet=True, Body="Sol A 3", Taxi=False)
        self.assert_activity("On Foot", "on_foot.webp")
        await self.flags(PLANET)
        self.assertEqual(self.processor.rpc_dict()["details"], "Sol A 3")
        await self.send("LaunchSRV", PlayerControlled=True, SRVType="testbuggy")
        self.assert_activity("Driving SRV", "srv.webp")
        await self.send("Disembark", OnPlanet=True, SRV=True, Taxi=False)
        self.assert_activity("On Foot", "on_foot.webp")
        await self.send("Embark", OnPlanet=True, SRV=True, Taxi=False)
        self.assert_activity("Driving SRV", "srv.webp")
        await self.send("DockSRV")
        self.assert_activity("Landed", "mandalay.webp")

    async def test_start_on_foot_docked_location(self):
        await self.send("Fileheader", gameversion="4.0", build="test")
        await self.send(
            "LoadGame", Commander="Test", Ship="explorationsuit_class1", GameMode="Solo"
        )
        await self.send(
            "Location",
            ENTERED,
            StarSystem="Sol",
            Docked=True,
            OnFoot=True,
            StationName="Galileo",
            BodyType="Station",
        )
        await self.flags(CONCOURSE)
        self.assert_activity("In Concourse", "concourse.webp")
        await self.flags(HANGAR, LAST)
        self.assert_activity("In Hangar", "logo_large.png")
        self.assertIsNone(self.processor.ship)

    async def test_location_onfoot_without_docked_key(self):
        await self.send(
            "Location",
            ENTERED,
            StarSystem="Sol",
            Body="Sol A 3",
            BodyType="Planet",
            OnFoot=True,
        )
        self.assert_activity("On Foot", "on_foot.webp")

    async def test_false_onfoot_not_classified(self):
        await self.send(
            "Location",
            StarSystem="Sol",
            Docked=True,
            StationName="Galileo",
            OnFoot=False,
        )
        await self.flags(HANGAR)
        self.assert_activity("Docked", "mandalay.webp")

    async def test_invalid_and_stale_snapshots(self):
        await self.disembark()
        await self.flags(HANGAR, BASE)
        self.assertIsNone(self.processor.rpc_dict()["state"])
        await self.flags(HANGAR)
        for value in (None, -1, "8193", True, 2**64):
            await self.flags(value, LAST)
            self.assert_activity("In Hangar", "mandalay.webp")
        await self.flags(CONCOURSE, ENTERED)
        self.assert_activity("In Hangar", "mandalay.webp")
        await self.flags(STATION, LAST)
        self.assertIsNone(self.processor.rpc_dict()["state"])

    async def test_legacy_and_rebuy_and_menu(self):
        await self.disembark()
        self.processor.legacy = True
        await self.flags(HANGAR)
        self.assertIsNone(self.processor.rpc_dict()["state"])
        self.processor.legacy = False
        await self.send("Died", LAST)
        await self.flags(CONCOURSE, LAST)
        self.assertEqual(self.processor.rpc_dict()["state"], "Rebuy Screen")
        await self.send("Resurrect", LAST)
        await self.flags(HANGAR, LAST)
        self.assertEqual(self.processor.rpc_dict()["state"], "Respawning")
        await self.send("Music", LAST, MusicTrack="MainMenu")
        await self.flags(CONCOURSE, LAST)
        self.assertEqual(self.processor.rpc_dict()["details"], "Main Menu")
        self.assertIsNone(self.processor.suit)
        self.assertIsNone(self.processor.ship)

    async def test_artwork_toggle_missing_asset_and_preview_path(self):
        await self.disembark()
        await self.flags(CONCOURSE)
        snapshot = self.processor.assets.active
        image = self.processor.rpc_dict()["large_image"]
        self.assertEqual(snapshot.local_image(image).name, "concourse.webp")
        self.assertTrue(snapshot.local_image(image).is_file())
        self.options.ship_icon = False
        self.assert_activity("In Concourse", "logo_large.png")
        self.options.ship_icon = True
        self.processor.assets.active = Snapshot(snapshot.root, None, snapshot.vessels)
        self.assert_activity("In Concourse", "logo_large.png")

    async def test_taxi_does_not_replace_known_ship(self):
        await self.disembark()
        await self.send("Embark", OnStation=True, StationName="Galileo", Taxi=True)
        self.assert_activity("Docked", "adder.webp")
        await self.send("Loadout", Ship="adder")
        await self.send("Disembark", OnStation=True, Taxi=True)
        await self.flags(HANGAR)
        self.assert_activity("In Hangar", "mandalay.webp")

    async def test_status_timer_changes_only_on_activity_transition(self):
        await self.disembark()
        await self.flags(HANGAR)
        first = self.tracker.timer.get_start("activity")
        session = self.tracker.timer.get_start("session")
        await self.flags(HANGAR, LAST)
        self.assertEqual(self.tracker.timer.get_start("activity"), first)
        await self.flags(CONCOURSE, LAST)
        self.assertEqual(
            self.tracker.timer.get_start("activity"), str(iso_to_unix(LAST))
        )
        self.assertEqual(self.tracker.timer.get_start("session"), session)


class StatusReaderTests(unittest.IsolatedAsyncioTestCase):
    async def test_poll_and_recover_from_bad_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Status.json"
            reader = StatusReader()
            self.assertIsNone(reader.poll(path))
            for raw in (
                b"",
                b"{",
                b"[]",
                b"\xff",
                b"x" * 65537,
                b'{"event":"Status","Flags2":true}',
                b'{"event":"Status","Flags":1}',
            ):
                path.write_bytes(raw)
                self.assertIsNone(reader.poll(path))
            event = {"event": "Status", "timestamp": LATER, "Flags2": HANGAR}
            path.write_text(json.dumps(event))
            self.assertEqual(reader.poll(path), event)
            self.assertIsNone(reader.poll(path))
            reader.reset()
            self.assertEqual(reader.poll(path), event)
            event["Flags2"] = CONCOURSE
            path.write_text(json.dumps(event))
            self.assertEqual(reader.poll(path), event)
            event["timestamp"] = "not-a-date"
            path.write_text(json.dumps(event))
            self.assertIsNone(read_status(path))

    async def test_journal_replays_before_status_and_emits_live_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "Journal.2027-01-01T000000.01.log"
            events = [
                {
                    "event": "Fileheader",
                    "timestamp": BASE,
                    "gameversion": "4.0",
                    "build": "test",
                },
                {
                    "event": "Disembark",
                    "timestamp": ENTERED,
                    "OnStation": True,
                    "Taxi": False,
                },
            ]
            path.write_text("".join(json.dumps(e) + "\n" for e in events))
            status = root / "Status.json"
            status.write_text(
                json.dumps({"event": "Status", "timestamp": LATER, "Flags2": HANGAR})
            )
            queue = asyncio.Queue()
            reader = journal_reader.JournalReader(queue)
            reader.file = reader.parse_journal(path)
            with patch.object(journal_reader, "game_active", return_value=True):
                task = asyncio.create_task(reader.read())
                try:
                    for name in ("Fileheader", "Disembark", "Status"):
                        event = await asyncio.wait_for(queue.get(), 2)
                        self.assertEqual(event["event"], name)
                    status.write_text(
                        json.dumps(
                            {"event": "Status", "timestamp": LAST, "Flags2": CONCOURSE}
                        )
                    )
                    event = await asyncio.wait_for(queue.get(), 2)
                    self.assertEqual(event["Flags2"], CONCOURSE)
                    with path.open("a") as handle:
                        handle.write(
                            json.dumps({"event": "Shutdown", "timestamp": LAST}) + "\n"
                        )
                    self.assertEqual(await asyncio.wait_for(task, 2), "Shutdown")
                finally:
                    if not task.done():
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    unittest.main()
