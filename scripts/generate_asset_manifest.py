#!/usr/bin/env python3
"""Generate or check the manifest for an already committed asset payload."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from elite_dangerous_rich_presence.asset_manifest import (  # noqa: E402
    IMAGE_PREFIX,
    LOGO_PATH,
    VESSELS_PATH,
    Manifest,
    file_info,
    validate_vessels,
)

MANIFEST = ROOT / "assets/manifest.json"
SCHEMA_APP_VERSION = "1.1.0"


def collect_files():
    paths = [VESSELS_PATH, LOGO_PATH]
    paths.extend(
        IMAGE_PREFIX + path.name
        for path in sorted((ROOT / IMAGE_PREFIX).glob("*.webp"))
    )
    files = {path: file_info(ROOT / path) for path in paths}
    validate_vessels((ROOT / VESSELS_PATH).read_bytes(), files)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--content-ref",
        help="Full commit SHA containing this exact payload (defaults to HEAD)",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Check manifest matches local payload without writing",
    )
    args = parser.parse_args()
    files = collect_files()
    old = (
        Manifest.parse(MANIFEST.read_bytes(), SCHEMA_APP_VERSION)
        if MANIFEST.exists()
        else None
    )
    if args.verify:
        if old is None or old.files != files:
            raise SystemExit("Asset manifest is missing or does not match source files")
        print(f"Verified asset revision {old.revision}: {len(files)} files")
        return
    if old and old.files == files:
        print(f"Asset revision {old.revision} unchanged")
        return
    ref = (
        args.content_ref
        or subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    )
    revision = old.revision + 1 if old else 1
    manifest = Manifest(revision, SCHEMA_APP_VERSION, ref, files)
    raw = manifest.to_bytes()
    Manifest.parse(raw, SCHEMA_APP_VERSION)
    MANIFEST.write_bytes(raw)
    print(f"Generated asset revision {revision}: {len(files)} files at {ref}")


if __name__ == "__main__":
    main()
