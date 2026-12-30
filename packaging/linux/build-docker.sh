#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

IMAGE="edrp-builder:ubuntu24.04"
PYTHON_VERSION="3.12.16"
WORKSPACE="$ROOT/build/ubuntu-workspace"
APPIMAGETOOL="${APPIMAGETOOL:-$HOME/.local/bin/appimagetool}"

if [[ "$(uname -m)" != "x86_64" ]]; then
    echo "Unsupported build architecture." >&2
    exit 1
fi

if [[ ! -x "$APPIMAGETOOL" ]]; then
    echo "appimagetool not found: $APPIMAGETOOL" >&2
    exit 1
fi

APPIMAGETOOL_SHA256="e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03"

echo "Verifying AppImageTool checksum..."

if ! printf '%s  %s\n' "$APPIMAGETOOL_SHA256" "$APPIMAGETOOL" | sha256sum -c -; then
    echo "AppImageTool checksum verification failed." >&2
    exit 1
fi

APPIMAGE_RUNTIME="${APPIMAGE_RUNTIME:-$HOME/.local/share/edrp-build/runtime-x86_64}"
APPIMAGE_RUNTIME_SHA256="617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46"

echo "Verifying AppImage runtime checksum..."

if ! printf '%s  %s\n' "$APPIMAGE_RUNTIME_SHA256" "$APPIMAGE_RUNTIME" | sha256sum -c -; then
    echo "AppImage runtime checksum verification failed." >&2
    exit 1
fi

echo "Preparing isolated build workspace..."

mkdir -p "$WORKSPACE/tools"

for directory in elite_dangerous_rich_presence assets packaging; do
    rm -rf -- "$WORKSPACE/$directory"
    cp -a "$ROOT/$directory" "$WORKSPACE/"
done

cp -a \
    pyproject.toml \
    uv.lock \
    .python-version \
    edrp-linux.spec \
    elite-dangerous-clean.ico \
    README.md \
    LICENSE \
    "$WORKSPACE/"

install -m 755 "$APPIMAGETOOL" "$WORKSPACE/tools/appimagetool"
install -m 755 "$APPIMAGE_RUNTIME" "$WORKSPACE/tools/runtime-x86_64"

echo "Building Ubuntu Docker image..."

sudo docker build \
    --tag "$IMAGE" \
    --file packaging/linux/Dockerfile \
    packaging/linux/

echo "Building Linux packages..."

sudo docker run --rm \
    --user "$(id -u):$(id -g)" \
    --mount "type=bind,source=$WORKSPACE,target=/workspace" \
    --env HOME=/workspace/.container-home \
    --env APPIMAGE_RUNTIME=/workspace/tools/runtime-x86_64 \
    --env APPIMAGETOOL=/workspace/tools/appimagetool \
    --env APPIMAGE_EXTRACT_AND_RUN=1 \
    --env UV_LOCKED=1 \
    --env UV_PYTHON="$PYTHON_VERSION" \
    --env LANG=C.UTF-8 \
    --workdir /workspace \
    "$IMAGE" bash -c '
set -euo pipefail

mkdir -p "$HOME"

uv python install "$UV_PYTHON"
uv sync --locked --python "$UV_PYTHON"

bash packaging/linux/build.sh

VERSION="$(uv run --locked python -c "from elite_dangerous_rich_presence import __version__; print(__version__)")"

cd dist

gzip -t "EDRP-${VERSION}-x86_64.tar.gz"

sha256sum \
    "EDRP-${VERSION}-x86_64.AppImage" \
    "EDRP-${VERSION}-x86_64.tar.gz" \
    > SHA256SUMS

sha256sum -c SHA256SUMS
'

echo "Ubuntu packaging completed."
echo "Packages available in: $WORKSPACE/dist/"