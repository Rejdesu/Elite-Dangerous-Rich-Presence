FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    binutils \
    file \
    libgl1 \
    libegl1 \
    libglib2.0-0t64 \
    libgtk-3-0t64 \
    libsqlite3-0 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxkbcommon-x11-0 \
    libxcb-cursor0 \
    libxcb-icccm4 \
    libxcb-keysyms1 \
    libxcb-render-util0 \
    libxcb-shape0 \
    libxcb-xinerama0 \
    libxcb-xinput0 \
    libwayland-client0 \
    libwayland-cursor0 \
    libwayland-egl1 \
    libfontconfig1 \
    libfreetype6 \
    libnss3 \
    libasound2t64 \
    squashfs-tools \
    appstream \
    desktop-file-utils \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /uvx /usr/local/bin/

WORKDIR /workspace