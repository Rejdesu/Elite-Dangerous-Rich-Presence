import asyncio
from dataclasses import dataclass

import httpx
from loguru import logger
from packaging.version import InvalidVersion, Version

from elite_dangerous_rich_presence import __version__


REPOSITORY = "Rejdesu/Elite-Dangerous-Rich-Presence"

LATEST_RELEASE_URL = (
    f"https://github.com/{REPOSITORY}/releases/latest"
)

API_LATEST_RELEASE_URL = (
    f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
)

REQUEST_TIMEOUT = 10.0


@dataclass(frozen=True)
class UpdateInfo:
    current_version: str
    latest_version: str
    release_url: str


def is_newer_version(current: str, latest: str) -> bool:
    """Determine whether the latest version is newer."""
    return Version(latest) > Version(current)


async def check_for_update() -> UpdateInfo | None:
    """Check GitHub for a newer published release."""

    logger.debug("Checking for application updates")

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "Elite-Dangerous-Rich-Presence",
            },
        ) as client:
            response = await asyncio.wait_for(
                client.get(API_LATEST_RELEASE_URL),
                timeout=REQUEST_TIMEOUT,
            )

        if response.status_code == 404:
            logger.debug("Latest release unavailable")
            return None

        response.raise_for_status()

        release = response.json()

        if not isinstance(release, dict):
            logger.warning("Invalid release response")
            return None

        if release.get("draft") or release.get("prerelease"):
            return None

        tag = release.get("tag_name")

        if not isinstance(tag, str) or not tag.strip():
            logger.warning("Release version is missing")
            return None

        latest = str(Version(tag))
        current = str(Version(__version__))

        if not is_newer_version(current, latest):
            logger.debug("No newer application version available")
            return None

        logger.info(
            "Update available: {} -> {}",
            current,
            latest,
        )

        return UpdateInfo(
            current_version=current,
            latest_version=latest,
            release_url=LATEST_RELEASE_URL,
        )

    except InvalidVersion as error:
        logger.warning("Invalid release version: {}", error)

    except (httpx.HTTPError, TimeoutError) as error:
        logger.warning(
            "Update check failed: {}",
            type(error).__name__,
        )

    except ValueError:
        logger.warning("Unable to decode release response")

    return None