import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx

from elite_dangerous_rich_presence.asset_manager import AssetManager, BUNDLE_ROOT
from elite_dangerous_rich_presence.asset_manifest import (
    IMAGE_PREFIX,
    LOGO_PATH,
    MANIFEST_URL,
    VESSELS_PATH,
    FileInfo,
    Manifest,
)
from elite_dangerous_rich_presence.asset_updater import (
    CHECK_INTERVAL,
    check_once,
    watch_asset_updates,
)

SIDE = IMAGE_PREFIX + "sidewinder.webp"
RHINO = IMAGE_PREFIX + "rhino.webp"


def manifest_for(revision, files, minimum="1.1.0"):
    return Manifest(
        revision,
        minimum,
        f"{revision:040x}",
        {
            path: FileInfo(hashlib.sha256(data).hexdigest(), len(data))
            for path, data in files.items()
        },
    )


def vessel_data(name="Sidewinder", extra=False):
    data = {
        "SHIPS": {"sidewinder": {"name": name, "image": "sidewinder.webp"}},
        "SUITS": {},
        "SRVS": {},
    }
    if extra:
        data["SRVS"]["new_srv"] = {"name": "New SRV", "image": "rhino.webp"}
    return json.dumps(data).encode()


class AssetTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication

        cls.qt_app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bundle = self.root / "bundle"
        self.cache = self.root / "cache"
        self.files = {
            path: (BUNDLE_ROOT / path).read_bytes() for path in (SIDE, LOGO_PATH)
        }
        self.files[VESSELS_PATH] = vessel_data()
        self.baseline = manifest_for(1, self.files)
        for path, data in self.files.items():
            destination = self.bundle / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        (self.bundle / "assets/manifest.json").write_bytes(self.baseline.to_bytes())
        self.manager = AssetManager(self.bundle, self.cache)
        self.requests = []

    def client(self, manifest, files, *, raw=None, overrides=None):
        def handle(request):
            url = str(request.url)
            self.requests.append(url)
            if url == MANIFEST_URL:
                return httpx.Response(
                    200, content=raw if raw is not None else manifest.to_bytes()
                )
            for path, data in files.items():
                if url == manifest.url(path):
                    return httpx.Response(
                        200, content=(overrides or {}).get(path, data)
                    )
            return httpx.Response(404)

        return httpx.AsyncClient(transport=httpx.MockTransport(handle))

    async def install(self, revision, files, **kwargs):
        manifest = manifest_for(revision, files)
        async with self.client(manifest, files, **kwargs) as client:
            return await check_once(self.manager, client)

    def test_bundled_offline_baseline(self):
        self.assertEqual(self.manager.active.revision, 1)
        self.assertEqual(
            self.manager.active.local_image(
                self.manager.active.image_url("sidewinder")
            ),
            self.bundle / SIDE,
        )
        self.assertEqual(
            self.manager.active.local_image("https://example.org/a.webp"),
            self.bundle / LOGO_PATH,
        )

    async def test_incremental_new_vessel_and_no_redownload(self):
        changed = self.files | {
            VESSELS_PATH: vessel_data(extra=True),
            RHINO: (BUNDLE_ROOT / RHINO).read_bytes(),
        }
        self.assertTrue(await self.install(2, changed))
        manifest = manifest_for(2, changed)
        self.assertEqual(
            set(self.requests),
            {MANIFEST_URL, manifest.url(VESSELS_PATH), manifest.url(RHINO)},
        )
        self.assertEqual(len(self.requests), 3)
        self.assertTrue(self.manager.active.is_srv("NEW_SRV"))
        self.assertEqual(self.manager.active.image_url("new_srv"), manifest.url(RHINO))
        self.assertEqual(
            self.manager.active.local_image(manifest.url(RHINO)).read_bytes(),
            changed[RHINO],
        )
        self.requests.clear()
        self.assertFalse(await self.install(2, changed))
        self.assertEqual(self.requests, [MANIFEST_URL])
        self.assertEqual(AssetManager(self.bundle, self.cache).active.revision, 2)

    async def test_named_vessel_update_and_fallback_on_network_error(self):
        changed = self.files | {VESSELS_PATH: vessel_data("New name")}
        self.assertTrue(await self.install(2, changed))

        def offline(request):
            raise httpx.ConnectError("offline", request=request)

        async with httpx.AsyncClient(transport=httpx.MockTransport(offline)) as client:
            self.assertFalse(await check_once(self.manager, client))
        self.assertEqual(self.manager.active.vessel("sidewinder")["name"], "New name")

    async def test_bad_hash_and_wrong_size_do_not_activate(self):
        changed = self.files | {VESSELS_PATH: vessel_data("New name")}
        for wrong in (
            b"x" * len(changed[VESSELS_PATH]),
            b"short",
            changed[VESSELS_PATH] + b"!",
        ):
            self.assertFalse(
                await self.install(2, changed, overrides={VESSELS_PATH: wrong})
            )
            self.assertEqual(self.manager.active.revision, 1)
            self.assertEqual(list(self.manager.revisions_dir.iterdir()), [])
            self.assertEqual(list(self.cache.glob("staging-*")), [])

    async def test_invalid_vessel_json_rejected_even_with_correct_hash(self):
        changed = self.files | {
            VESSELS_PATH: vessel_data(extra=True)
        }  # missing new image
        self.assertFalse(await self.install(2, changed))
        self.assertEqual(self.manager.active.revision, 1)
        changed = self.files | {VESSELS_PATH: b"not json"}
        self.assertFalse(await self.install(2, changed))
        self.assertEqual(self.manager.active.revision, 1)

    async def test_invalid_image_rejected_even_with_correct_hash(self):
        self.assertFalse(await self.install(2, self.files | {SIDE: b"not a webp"}))
        self.assertEqual(self.manager.active.revision, 1)

    async def test_unsafe_incompatible_and_malformed_manifest(self):
        raw = json.loads(manifest_for(2, self.files).to_bytes())
        for alteration in (
            {"schema_version": 2},
            {"minimum_app_version": "2.0.0"},
            {"content_ref": "master"},
            {"revision": True},
            {"files": raw["files"] | {"../evil.py": raw["files"][SIDE]}},
            {
                "files": raw["files"]
                | {"assets/ships/../../evil.webp": raw["files"][SIDE]}
            },
        ):
            self.requests.clear()
            async with self.client(
                self.baseline, self.files, raw=json.dumps(raw | alteration).encode()
            ) as client:
                self.assertFalse(await check_once(self.manager, client))
            self.assertEqual(self.requests, [MANIFEST_URL])
        self.assertEqual(self.manager.active.revision, 1)

    async def test_no_downgrade_or_same_revision_replacement(self):
        changed = self.files | {VESSELS_PATH: vessel_data("New name")}
        self.assertTrue(await self.install(3, changed))
        self.assertFalse(await self.install(2, self.files))
        self.assertFalse(await self.install(3, self.files))
        self.assertEqual(self.manager.active.revision, 3)
        self.assertEqual(self.manager.active.vessel("sidewinder")["name"], "New name")

    async def test_corrupted_cache_recovers_previous_and_can_repair(self):
        two = self.files | {VESSELS_PATH: vessel_data("Two")}
        three = self.files | {VESSELS_PATH: vessel_data("Three")}
        self.assertTrue(await self.install(2, two))
        previous = self.manager.active.root
        self.assertTrue(await self.install(3, three))
        (self.manager.active.root / SIDE).write_bytes(b"corrupt")
        recovered = AssetManager(self.bundle, self.cache)
        self.assertEqual(recovered.active.root, previous)
        self.manager = recovered
        self.assertTrue(await self.install(3, three))
        self.assertEqual(self.manager.active.revision, 3)
        self.assertEqual(self.manager.active.vessel("sidewinder")["name"], "Three")
        self.assertEqual((previous / SIDE).read_bytes(), self.files[SIDE])

    async def test_interrupted_update_preserves_revision_and_cleans_staging(self):
        started = asyncio.Event()
        changed = self.files | {VESSELS_PATH: vessel_data("Two")}
        manifest = manifest_for(2, changed)

        async def handle(request):
            if str(request.url) == MANIFEST_URL:
                return httpx.Response(200, content=manifest.to_bytes())
            started.set()
            await asyncio.Event().wait()

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            task = asyncio.create_task(check_once(self.manager, client))
            await asyncio.wait_for(started.wait(), timeout=5)
            self.assertEqual(AssetManager(self.bundle, self.cache).active.revision, 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertEqual(self.manager.active.revision, 1)
        self.assertEqual(list(self.cache.glob("staging-*")), [])
        self.assertEqual(list(self.manager.revisions_dir.iterdir()), [])

    async def test_always_checks_at_startup_and_every_six_hours(self):
        from unittest.mock import Mock

        callback = Mock()
        with patch(
            "elite_dangerous_rich_presence.asset_updater.check_once",
            new=AsyncMock(side_effect=[True, False, asyncio.CancelledError]),
        ) as check:
            with patch(
                "elite_dangerous_rich_presence.asset_updater.asyncio.sleep",
                new=AsyncMock(),
            ) as sleep:
                with self.assertRaises(asyncio.CancelledError):
                    await watch_asset_updates(self.manager, callback)
        self.assertEqual(check.await_count, 3)
        self.assertEqual(CHECK_INTERVAL, 21600)
        self.assertEqual(
            [call.args for call in sleep.await_args_list], [(21600,), (21600,)]
        )
        callback.assert_called_once()

    def test_full_bundled_manifest_and_artwork(self):
        from elite_dangerous_rich_presence.asset_updater import verify_image

        manager = AssetManager(BUNDLE_ROOT, self.root / "full-cache")
        self.assertGreaterEqual(manager.active.revision, 1)
        self.assertEqual(
            len(manager.active.manifest.files),
            2 + len(list((BUNDLE_ROOT / IMAGE_PREFIX).glob("*.webp"))),
        )
        for path in manager.active.manifest.files:
            if path != VESSELS_PATH:
                verify_image(BUNDLE_ROOT / path)

    def test_generator_verifies_and_increments_only_on_change(self):
        source = self.root / "source"
        shutil.copytree(self.bundle, source)
        package = source / "elite_dangerous_rich_presence"
        for name in ("__init__.py", "asset_manifest.py"):
            shutil.copyfile(
                BUNDLE_ROOT / "elite_dangerous_rich_presence" / name, package / name
            )
        (source / "scripts").mkdir()
        generator = source / "scripts/generate_asset_manifest.py"
        shutil.copyfile(BUNDLE_ROOT / "scripts/generate_asset_manifest.py", generator)

        def run(*args):
            return subprocess.run(
                [sys.executable, str(generator), *args], capture_output=True, text=True
            )

        self.assertEqual(run("--verify").returncode, 0)
        original = (source / "assets/manifest.json").read_bytes()
        self.assertEqual(run("--content-ref", "2" * 40).returncode, 0)
        self.assertEqual((source / "assets/manifest.json").read_bytes(), original)
        (source / VESSELS_PATH).write_bytes(vessel_data("Updated"))
        self.assertNotEqual(run("--verify").returncode, 0)
        self.assertEqual(run("--content-ref", "2" * 40).returncode, 0)
        manifest = Manifest.parse(
            (source / "assets/manifest.json").read_bytes(), "1.1.0"
        )
        self.assertEqual(manifest.revision, 2)
        self.assertEqual(manifest.content_ref, "2" * 40)
        self.assertEqual(run("--verify").returncode, 0)

    async def test_previous_interrupted_staging_is_cleaned(self):
        staging = self.cache / "staging-abandoned"
        staging.mkdir(parents=True)
        (staging / "partial").write_bytes(b"partial")
        self.assertFalse(await self.install(1, self.files))
        self.assertFalse(staging.exists())

    async def test_new_srv_live_classification_and_discord_payload(self):
        from elite_dangerous_rich_presence.event_processor import EventProcessor

        processor = EventProcessor(self.manager)
        await processor(
            {
                "event": "LoadGame",
                "Commander": "Test",
                "Ship": "new_srv",
                "GameMode": "Solo",
            }
        )
        self.assertEqual(processor.ship, "new_srv")
        await processor(
            {"event": "Location", "StarSystem": "Sol", "Docked": False, "InSRV": True}
        )
        self.assertIsNone(processor.srv)
        self.assertNotIn("New SRV", processor.rpc_dict()["large_text"] or "")
        changed = self.files | {
            VESSELS_PATH: vessel_data(extra=True),
            RHINO: (BUNDLE_ROOT / RHINO).read_bytes(),
        }
        self.assertTrue(await self.install(2, changed))
        processor.reconcile_vessel()
        rpc = processor.rpc_dict()
        self.assertIn("Driving New SRV", rpc["state"])
        self.assertEqual(rpc["large_image"], self.manager.active.image_url("new_srv"))

    async def test_activity_artwork_updates_without_vessel_schema_change(self):
        from elite_dangerous_rich_presence.event_processor import EventProcessor
        from elite_dangerous_rich_presence.status_reader import (
            ON_FOOT,
            ON_FOOT_SOCIAL_SPACE,
        )

        processor = EventProcessor(self.manager)
        await processor({"event": "Disembark", "OnStation": True, "Taxi": False})
        await processor(
            {
                "event": "Status",
                "timestamp": "2027-01-01T00:00:00Z",
                "Flags2": ON_FOOT | ON_FOOT_SOCIAL_SPACE,
            }
        )
        self.assertEqual(processor.rpc_dict()["state"].split(" - ")[0], "In Concourse")
        self.assertEqual(
            processor.rpc_dict()["large_image"], self.manager.active.image_url()
        )
        concourse = IMAGE_PREFIX + "concourse.webp"
        on_foot = IMAGE_PREFIX + "on_foot.webp"
        changed = self.files | {
            path: (BUNDLE_ROOT / path).read_bytes() for path in (concourse, on_foot)
        }
        self.assertTrue(await self.install(2, changed))
        second = processor.rpc_dict()["large_image"]
        self.assertEqual(second, self.manager.active.manifest.url(concourse))
        self.assertEqual(
            self.manager.active.local_image(second).read_bytes(), changed[concourse]
        )
        self.requests.clear()
        newer = changed | {concourse: changed[on_foot]}
        self.assertTrue(await self.install(3, newer))
        self.assertEqual(
            set(self.requests),
            {MANIFEST_URL, self.manager.active.manifest.url(concourse)},
        )
        third = processor.rpc_dict()["large_image"]
        self.assertNotEqual(second, third)
        self.assertEqual(
            self.manager.active.local_image(third).read_bytes(), newer[concourse]
        )

    async def test_existing_ship_artwork_refreshes_local_preview_and_rpc(self):
        from elite_dangerous_rich_presence.app_state import AppState
        from elite_dangerous_rich_presence.discord_connection import DiscordConnection
        from elite_dangerous_rich_presence.event_processor import EventProcessor
        from elite_dangerous_rich_presence.user_controls.overview import OverviewOptions

        app = self.qt_app
        state = AppState(self.manager)
        overview = OverviewOptions(state)
        connection = DiscordConnection(state)
        processor = EventProcessor(self.manager)
        await processor(
            {
                "event": "LoadGame",
                "Commander": "Test",
                "Ship": "sidewinder",
                "GameMode": "Solo",
            }
        )
        connection.set_activity(processor.rpc_dict())
        first = overview.asset_label.pixmap().toImage().copy()
        url = connection.activity["large_image"]
        changed = self.files | {SIDE: (BUNDLE_ROOT / RHINO).read_bytes()}
        self.assertTrue(await self.install(2, changed))
        connection.set_activity(processor.rpc_dict())
        state.assets_changed.emit()
        self.assertNotEqual(connection.activity["large_image"], url)
        self.assertTrue(
            self.manager.active.local_image(
                connection.activity["large_image"]
            ).is_file()
        )
        self.assertNotEqual(first, overview.asset_label.pixmap().toImage())
        connection.presence = SimpleNamespace(update=AsyncMock())
        connection.connected = True
        self.assertTrue(await connection.publish())
        connection.presence.update.assert_awaited_once_with(**connection.activity)
        overview.close()
        app.processEvents()


if __name__ == "__main__":
    unittest.main()
