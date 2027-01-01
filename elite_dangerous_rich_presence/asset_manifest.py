"""Shared, bounded asset manifest and vessel database validation."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

REPOSITORY = "Rejdesu/Elite-Dangerous-Rich-Presence-Linux"
RAW_ROOT = f"https://raw.githubusercontent.com/{REPOSITORY}"
MANIFEST_URL = f"{RAW_ROOT}/master/assets/manifest.json"
VESSELS_PATH = "elite_dangerous_rich_presence/vessels.json"
LOGO_PATH = "assets/logo_large.png"
IMAGE_PREFIX = "assets/ships/"
MANIFEST_MAX = 256 * 1024
JSON_MAX = 512 * 1024
FILE_MAX = 8 * 1024 * 1024
TOTAL_MAX = 64 * 1024 * 1024
MAX_FILES = 256
CATEGORIES = ("SHIPS", "SUITS", "SRVS")
IMAGE_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,100}\.webp\Z")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", value
    ):
        raise ValueError("Invalid application version")
    return tuple(map(int, value.split(".")))


def strict_json(raw):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=object_pairs)


def asset_path(path):
    return isinstance(path, str) and (
        path in (VESSELS_PATH, LOGO_PATH)
        or (
            path.startswith(IMAGE_PREFIX)
            and IMAGE_NAME.fullmatch(path[len(IMAGE_PREFIX) :])
        )
    )


@dataclass(frozen=True)
class FileInfo:
    sha256: str
    size: int


@dataclass(frozen=True)
class Manifest:
    revision: int
    minimum_app_version: str
    content_ref: str
    files: dict[str, FileInfo]

    @classmethod
    def parse(cls, raw: bytes, app_version: str):
        if len(raw) > MANIFEST_MAX:
            raise ValueError("Manifest too large")
        data = strict_json(raw)
        if not isinstance(data, dict) or set(data) != {
            "schema_version",
            "revision",
            "minimum_app_version",
            "content_ref",
            "files",
        }:
            raise ValueError("Invalid manifest fields")
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise ValueError("Unsupported asset schema")
        revision = data["revision"]
        if type(revision) is not int or not 1 <= revision <= 2**31 - 1:
            raise ValueError("Invalid asset revision")
        minimum = data["minimum_app_version"]
        if version_tuple(minimum) > version_tuple(app_version):
            raise ValueError("Asset revision needs a newer application")
        ref = data["content_ref"]
        if not isinstance(ref, str) or not HEX40.fullmatch(ref):
            raise ValueError("Invalid immutable GitHub content reference")
        entries = data["files"]
        if not isinstance(entries, dict) or not 2 <= len(entries) <= MAX_FILES:
            raise ValueError("Invalid asset file count")
        if not {VESSELS_PATH, LOGO_PATH} <= entries.keys():
            raise ValueError("Required assets missing")
        files = {}
        for path, info in entries.items():
            if (
                not asset_path(path)
                or not isinstance(info, dict)
                or set(info) != {"sha256", "size"}
            ):
                raise ValueError("Invalid asset path or file metadata")
            digest, size = info["sha256"], info["size"]
            if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                raise ValueError("Invalid SHA-256")
            limit = JSON_MAX if path == VESSELS_PATH else FILE_MAX
            if type(size) is not int or not 1 <= size <= limit:
                raise ValueError("Invalid asset size")
            files[path] = FileInfo(digest, size)
        if sum(info.size for info in files.values()) > TOTAL_MAX:
            raise ValueError("Asset revision too large")
        return cls(revision, minimum, ref, files)

    def url(self, path):
        if path not in self.files:
            raise ValueError("Asset is not in manifest")
        return f"{RAW_ROOT}/{self.content_ref}/{path}"

    def to_bytes(self):
        return (
            json.dumps(
                {
                    "schema_version": 1,
                    "revision": self.revision,
                    "minimum_app_version": self.minimum_app_version,
                    "content_ref": self.content_ref,
                    "files": {
                        path: {"sha256": info.sha256, "size": info.size}
                        for path, info in sorted(self.files.items())
                    },
                },
                indent=4,
            )
            + "\n"
        ).encode()


def file_info(path: Path):
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
        size = path.stat().st_size
    return FileInfo(digest, size)


def file_matches(path: Path, expected: FileInfo):
    try:
        return (
            path.is_file()
            and not path.is_symlink()
            and path.stat().st_size == expected.size
            and file_info(path) == expected
        )
    except OSError:
        return False


def read_bounded(path: Path, limit: int):
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Asset file exceeds size limit")
    return data


def validate_vessels(raw: bytes, files):
    if len(raw) > JSON_MAX:
        raise ValueError("Vessel database too large")
    data = strict_json(raw)
    if not isinstance(data, dict) or set(data) != set(CATEGORIES):
        raise ValueError("Invalid vessel categories")
    seen = set()
    for category in CATEGORIES:
        entries = data[category]
        if not isinstance(entries, dict) or len(entries) > 1000:
            raise ValueError("Invalid vessel entries")
        for identifier, vessel in entries.items():
            if (
                not re.fullmatch(r"[a-z0-9_$-]{1,128}", identifier)
                or identifier in seen
                or not isinstance(vessel, dict)
                or set(vessel) != {"name", "image"}
            ):
                raise ValueError("Invalid or duplicate vessel identifier")
            seen.add(identifier)
            name, image = vessel["name"], vessel["image"]
            if (
                not isinstance(name, str)
                or not name.strip()
                or len(name) > 128
                or any(ord(char) < 32 for char in name)
            ):
                raise ValueError("Invalid vessel name")
            if image is not None and (
                not isinstance(image, str)
                or not IMAGE_NAME.fullmatch(image)
                or IMAGE_PREFIX + image not in files
            ):
                raise ValueError("Vessel references missing or invalid artwork")
    return data
