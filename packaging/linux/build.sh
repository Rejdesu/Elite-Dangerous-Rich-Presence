#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

VERSION="$(uv run python -c 'from elite_dangerous_rich_presence import __version__; print(__version__)')"
ARCH="$(uname -m)"
APP_ID="io.github.rejdesu.edrp"
APPDIR="$ROOT/build/EDRP.AppDir"
RESOURCES="$ROOT/packaging/linux"
APPIMAGETOOL="${APPIMAGETOOL:-$HOME/.local/bin/appimagetool}"
OUTPUT="$ROOT/dist/EDRP-${VERSION}-${ARCH}"

if [[ "$ARCH" != "x86_64" ]]; then
    echo "Unsupported build architecture: $ARCH" >&2
    exit 1
fi

if [[ ! -x "$APPIMAGETOOL" ]]; then
    echo "appimagetool not found: $APPIMAGETOOL" >&2
    exit 1
fi

echo "Building EDRP $VERSION for $ARCH..."

uv run pyinstaller --clean --noconfirm edrp-linux.spec

echo "Preparing AppDir..."

rm -rf -- "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/metainfo"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"

cp -a dist/EDRP/. "$APPDIR/usr/bin/"
cp LICENSE "$APPDIR/usr/bin/"

install -m 755 "$RESOURCES/AppRun" "$APPDIR/AppRun"

install -m 644 \
    "$RESOURCES/edrp.desktop" \
    "$APPDIR/usr/share/applications/$APP_ID.desktop"

install -m 644 \
    "$RESOURCES/edrp.png" \
    "$APPDIR/usr/share/icons/hicolor/256x256/apps/edrp.png"

install -m 644 \
    "$RESOURCES/edrp.metainfo.xml" \
    "$APPDIR/usr/share/metainfo/$APP_ID.appdata.xml"

ln -s usr/share/applications/$APP_ID.desktop "$APPDIR/$APP_ID.desktop"
ln -s usr/share/icons/hicolor/256x256/apps/edrp.png "$APPDIR/edrp.png"
ln -s edrp.png "$APPDIR/.DirIcon"

echo "Generating AppImage..."

APPIMAGE_ARGS=()

if [[ -n "${APPIMAGE_RUNTIME:-}" ]]; then
    if [[ ! -f "$APPIMAGE_RUNTIME" ]]; then
        echo "AppImage runtime not found: $APPIMAGE_RUNTIME" >&2
        exit 1
    fi

    APPIMAGE_ARGS+=(--runtime-file "$APPIMAGE_RUNTIME")
fi

ARCH="$ARCH" "$APPIMAGETOOL" "${APPIMAGE_ARGS[@]}" \
    "$APPDIR" \
    "$OUTPUT.AppImage"

echo "Generating portable archive..."

cp LICENSE dist/EDRP/LICENSE

tar -czf "$OUTPUT.tar.gz" -C dist EDRP

echo "Packaging completed."

ls -lh "$OUTPUT.AppImage" "$OUTPUT.tar.gz"
