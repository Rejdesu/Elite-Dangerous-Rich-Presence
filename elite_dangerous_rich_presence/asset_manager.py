"""Read verified local asset snapshots; no networking or Qt dependencies."""

from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.app_paths import ASSET_DATA_DIR
from elite_dangerous_rich_presence.asset_manifest import (
    CATEGORIES,
    IMAGE_PREFIX,
    JSON_MAX,
    LOGO_PATH,
    MANIFEST_MAX,
    RAW_ROOT,
    VESSELS_PATH,
    Manifest,
    file_matches,
    read_bounded,
    validate_vessels,
)

BUNDLE_ROOT = Path(__file__).resolve().parents[1]
FALLBACK_REF = "6511d3f58dd043864b4ee11217ffc94a6a5d122c"


@dataclass(frozen=True)
class Snapshot:
    root: Path
    manifest: Manifest | None
    vessels: dict

    @property
    def revision(self):
        return self.manifest.revision if self.manifest else 0

    @property
    def content_ref(self):
        return self.manifest.content_ref if self.manifest else FALLBACK_REF

    def vessel(self, identifier):
        if identifier:
            for category in CATEGORIES:
                if identifier.lower() in self.vessels[category]:
                    return self.vessels[category][identifier.lower()]
        return None

    def is_srv(self, identifier):
        return bool(identifier and identifier.lower() in self.vessels["SRVS"])

    def image_url(self, identifier=None):
        vessel = self.vessel(identifier)
        path = (
            IMAGE_PREFIX + vessel["image"] if vessel and vessel["image"] else LOGO_PATH
        )
        return f"{RAW_ROOT}/{self.content_ref}/{path}"

    def activity_image_url(self, filename):
        """Activity artwork uses the same verified snapshot as vessel artwork."""
        path = IMAGE_PREFIX + filename
        if self.manifest and path in self.manifest.files:
            return self.manifest.url(path)
        return self.image_url()

    def local_image(self, url):
        prefix = f"{RAW_ROOT}/{self.content_ref}/"
        if self.manifest and isinstance(url, str) and url.startswith(prefix):
            path = url[len(prefix) :]
            if path in self.manifest.files and (
                path == LOGO_PATH or path.startswith(IMAGE_PREFIX)
            ):
                candidate = self.root / path
                if candidate.is_file():
                    return candidate
        return self.root / LOGO_PATH


class AssetManager:
    def __init__(
        self, bundle_root=BUNDLE_ROOT, cache_dir=ASSET_DATA_DIR, app_version=__version__
    ):
        self.bundle_root = Path(bundle_root)
        self.cache_dir = Path(cache_dir)
        self.revisions_dir = self.cache_dir / "revisions"
        self.app_version = app_version
        try:
            self.bundled = self.load_snapshot(
                self.bundle_root, self.bundle_root / "assets/manifest.json"
            )
        except (OSError, ValueError, RecursionError) as error:
            logger.warning("Bundled asset manifest invalid: {}", error)
            # A broken developer checkout must not prevent application startup.
            self.bundled = Snapshot(
                self.bundle_root, None, {category: {} for category in CATEGORIES}
            )
        self.active = self.bundled
        self.reload()

    def load_snapshot(self, root, manifest_path=None):
        manifest = Manifest.parse(
            read_bounded(manifest_path or root / "manifest.json", MANIFEST_MAX),
            self.app_version,
        )
        for path, info in manifest.files.items():
            if not file_matches(root / path, info):
                raise ValueError(f"Invalid asset: {path}")
        vessels = validate_vessels(
            read_bounded(root / VESSELS_PATH, JSON_MAX), manifest.files
        )
        return Snapshot(root, manifest, vessels)

    def reload(self):
        """Choose highest valid cached revision, otherwise bundled baseline."""
        best = self.bundled
        try:
            candidates = sorted(self.revisions_dir.iterdir(), reverse=True)
        except OSError:
            candidates = []
        for root in candidates:
            if (
                not root.is_dir()
                or root.is_symlink()
                or not root.name[:10].isdigit()
                or root.name[10:11] != "-"
            ):
                continue
            if int(root.name[:10]) <= best.revision:
                continue
            try:
                candidate = self.load_snapshot(root)
            except (OSError, ValueError, RecursionError) as error:
                logger.debug(
                    "Ignoring invalid cached asset revision {}: {}", root.name, error
                )
                continue
            # Same revision is immutable. Prefer the verified bundle over a conflicting cache.
            if (
                candidate.revision == int(root.name[:10])
                and candidate.revision > best.revision
            ):
                best = candidate
                break
        changed = self.active != best
        self.active = best
        if changed:
            logger.info("Using asset revision {}", best.revision)
        return changed

    def reusable_file(self, path, info):
        for snapshot in (self.active, self.bundled):
            candidate = snapshot.root / path
            if file_matches(candidate, info):
                return candidate
        return None
