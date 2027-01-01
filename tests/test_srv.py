import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from elite_dangerous_rich_presence import event_processor
from elite_dangerous_rich_presence.event_processor import EventProcessor, Status


class SRVTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.processor = EventProcessor()
        self.options = SimpleNamespace(**dict.fromkeys((
            "location", "activity", "gamemode", "multicrew_mode",
            "party_size", "cmdr", "ship_text", "power", "ship_icon",
            "time_elapsed",
        ), True))
        self.options.gamemode = False
        self.enterContext(patch.object(
            event_processor, "settings",
            SimpleNamespace(rich_presence=self.options),
        ))
        await self.send("LoadGame", Commander="Test", Ship="sidewinder",
                        GameMode="Solo")

    async def send(self, name, **fields):
        await self.processor({"event": name, **fields})

    async def test_srv_launch_selects_name_and_artwork(self):
        assets = Path(__file__).resolve().parents[1] / "assets" / "ships"
        cases = (
            ("testbuggy", "SRV", "srv.webp"),
            ("combat_multicrew_srv_01", "Scorpion", "scorpion.webp"),
            ("mev_rhino", "Rhino", "rhino.webp"),
        )
        for identifier, name, image in cases:
            with self.subTest(identifier=identifier):
                await self.send("LaunchSRV", PlayerControlled=True,
                                SRVType=identifier.upper())
                rpc = self.processor.rpc_dict()
                self.assertIs(self.processor.status, Status.SRV)
                self.assertEqual(rpc["state"], f"Driving {name}")
                self.assertIn(name, rpc["large_text"])
                self.assertEqual(
                    rpc["large_image"],
                    self.processor.assets.active.image_url(identifier),
                )
                self.assertTrue((assets / image).is_file())
                await self.send("DockSRV")
                await self.send("Loadout", Ship="sidewinder")
                self.assertTrue(
                    self.processor.rpc_dict()["large_image"].endswith(
                        "/ships/sidewinder.webp"
                    )
                )

    async def test_loading_game_in_rhino(self):
        await self.send("LoadGame", Commander="Test", Ship="mev_rhino",
                        GameMode="Solo")
        await self.send("Location", StarSystem="Sol", Docked=False,
                        Body="Earth", BodyType="Planet", InSRV=True)
        self.assertEqual(self.processor.rpc_dict()["state"], "Driving Rhino")
        self.assertTrue(
            self.processor.rpc_dict()["large_image"].endswith("/ships/rhino.webp")
        )

    async def test_unknown_srv_and_disabled_artwork_use_default(self):
        await self.send("LaunchSRV", PlayerControlled=True,
                        SRVType="unknown_srv")
        self.assertEqual(self.processor.rpc_dict()["large_image"],
                         self.processor.assets.active.image_url())
        await self.send("LaunchSRV", PlayerControlled=True,
                        SRVType="mev_rhino")
        self.options.ship_icon = False
        self.assertEqual(self.processor.rpc_dict()["large_image"],
                         self.processor.assets.active.image_url())


if __name__ == "__main__":
    unittest.main()
