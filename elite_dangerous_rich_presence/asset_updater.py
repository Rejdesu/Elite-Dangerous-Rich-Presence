"""Silent transactional background updates, using only approved GitHub asset URLs."""

import asyncio
import fcntl
import hashlib
import os
import shutil
import tempfile
import uuid
from dataclasses import replace
from pathlib import Path

import httpx
from loguru import logger
from PySide6.QtGui import QImageReader

from elite_dangerous_rich_presence.asset_manifest import (
    MANIFEST_MAX,
    MANIFEST_URL,
    VESSELS_PATH,
    Manifest,
    file_matches,
)

CHECK_INTERVAL = 6 * 60 * 60
REQUEST_TIMEOUT = 15.0
CHECK_TIMEOUT = 180.0
MAX_IMAGE_DIMENSION = 4096


def verify_image(path):
    reader = QImageReader(str(path))
    expected_format = b"webp" if path.suffix == ".webp" else b"png"
    if bytes(reader.format()).lower() != expected_format:
        raise ValueError(f"Unexpected image format: {path.name}")
    size = reader.size()
    if (
        not size.isValid()
        or not 1 <= size.width() <= MAX_IMAGE_DIMENSION
        or not 1 <= size.height() <= MAX_IMAGE_DIMENSION
    ):
        raise ValueError(f"Invalid image size: {path.name}")
    if reader.read().isNull():
        raise ValueError(f"Invalid image: {path.name}")


def verify_response(response):
    response.raise_for_status()
    if response.headers.get("content-encoding", "identity").lower() != "identity":
        raise ValueError("Unexpected encoded asset response")


async def fetch_manifest(client, app_version):
    async with client.stream("GET", MANIFEST_URL) as response:
        verify_response(response)
        payload = bytearray()
        async for chunk in response.aiter_bytes(65536):
            if len(payload) + len(chunk) > MANIFEST_MAX:
                raise ValueError("Remote manifest too large")
            payload.extend(chunk)
    return Manifest.parse(bytes(payload), app_version)


async def download_file(client, manifest, path, destination):
    expected = manifest.files[path]
    size = 0
    digest = hashlib.sha256()
    async with client.stream("GET", manifest.url(path)) as response:
        verify_response(response)
        with destination.open("xb") as handle:
            async for chunk in response.aiter_bytes(65536):
                size += len(chunk)
                if size > expected.size:
                    raise ValueError(f"Asset exceeds declared size: {path}")
                digest.update(chunk)
                handle.write(chunk)
            handle.flush()
            os.fsync(handle.fileno())
    if size != expected.size or digest.hexdigest() != expected.sha256:
        raise ValueError(f"Asset integrity check failed: {path}")


async def install_revision(manager, client, manifest):
    """Stage the complete revision, then publish with a same-filesystem rename."""
    if manifest.revision <= manager.active.revision:
        if (
            manifest.revision == manager.active.revision
            and manifest != manager.active.manifest
        ):
            logger.warning("Ignoring conflicting asset revision {}", manifest.revision)
        return False

    with tempfile.TemporaryDirectory(prefix="staging-", dir=manager.cache_dir) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        downloads = 0
        for path, info in manifest.files.items():
            destination = stage / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            reusable = manager.reusable_file(path, info)
            if reusable is not None:
                shutil.copyfile(reusable, destination)
            else:
                await download_file(client, manifest, path, destination)
                downloads += 1
            if not file_matches(destination, info):
                raise ValueError(f"Staged asset failed verification: {path}")
            if path != VESSELS_PATH:
                # Qt image handlers stay on the GUI thread; yield between images.
                verify_image(destination)
            await asyncio.sleep(0)
        (stage / "manifest.json").write_bytes(manifest.to_bytes())
        # Verify all hashes and the complete vessel database before exposing anything.
        snapshot = await asyncio.to_thread(manager.load_snapshot, stage)
        final = manager.revisions_dir / f"{manifest.revision:010d}-{uuid.uuid4().hex}"
        os.replace(stage, final)
        # No await between publication and switching the in-memory snapshot.
        manager.active = replace(snapshot, root=final)
        logger.info(
            "Installed asset revision {} ({} downloaded, {} reused)",
            manifest.revision,
            downloads,
            len(manifest.files) - downloads,
        )
        return True


async def check_once(manager, client=None):
    """Return whether active assets changed, including offline cache recovery."""
    original = manager.active
    try:
        manager.cache_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        manager.revisions_dir.mkdir(mode=0o700, exist_ok=True)
        with (manager.cache_dir / "update.lock").open("a+b") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                logger.debug("Another EDRP instance is updating assets")
                return False
            # Only the lock owner can remove abandoned staging directories.
            for path in manager.cache_dir.glob("staging-*"):
                if path.is_dir() and not path.is_symlink():
                    try:
                        shutil.rmtree(path)
                    except OSError as error:
                        logger.debug(
                            "Could not remove abandoned asset staging: {}", error
                        )
            manager.reload()
            logger.debug(
                "Checking for asset updates (revision {})", manager.active.revision
            )
            async with asyncio.timeout(CHECK_TIMEOUT):
                if client is None:
                    async with httpx.AsyncClient(
                        timeout=REQUEST_TIMEOUT,
                        follow_redirects=False,
                        headers={
                            "User-Agent": "EDRP-Assets/1",
                            "Accept-Encoding": "identity",
                        },
                    ) as http:
                        manifest = await fetch_manifest(http, manager.app_version)
                        await install_revision(manager, http, manifest)
                else:
                    manifest = await fetch_manifest(client, manager.app_version)
                    await install_revision(manager, client, manifest)
    except (
        OSError,
        ValueError,
        httpx.HTTPError,
        TimeoutError,
        RecursionError,
    ) as error:
        logger.warning("Asset update unavailable; retaining verified assets: {}", error)
    return manager.active != original


async def watch_asset_updates(manager, on_changed):
    """Always check at launch, then every six hours until shutdown."""
    while True:
        if await check_once(manager):
            on_changed()
        await asyncio.sleep(CHECK_INTERVAL)
