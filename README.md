 <div align="center">

<img src="packaging/linux/edrp.png" alt="EDRP Logo" width="100">

# Elite Dangerous Rich Presence

**Linux Edition**

A native Linux desktop application that displays your Elite Dangerous activity through Discord Rich Presence.

[![Platform](https://img.shields.io/badge/Platform-Linux-FCC624?logo=linux&logoColor=black)](https://www.kernel.org/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Qt](https://img.shields.io/badge/GUI-PySide6-41CD52?logo=qt&logoColor=white)](https://www.qt.io/qt-for-python)
[![License](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

[Releases](https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases) · [Report a Bug](https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/issues) · [Request a Feature](https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/issues)

<img src="images/overview.png" alt="EDRP Overview" width="750">

</div>

## About

Elite Dangerous Rich Presence (EDRP) monitors your in-game journal and automatically updates your Discord activity as you explore the galaxy.

Originally developed by [VeeLume](https://github.com/VeeLume), this fork brings EDRP to Linux with a redesigned interface, Steam Proton integration, improved Rich Presence functionality and standalone Linux packaging.

## Features

- Native desktop interface powered by PySide6.
- Automatic Steam Proton journal discovery across multiple Steam libraries.
- Manual journal directory selection.
- Live Discord Rich Presence preview.
- Dynamic location, activity, commander and vessel information.
- Dynamic ship, SRV, and on-foot activity artwork.
- Odyssey on-foot, concourse, and hangar presence using journal and Status.json telemetry.
- Session-based and activity-based elapsed timers.
- Game mode and party size information.
- Two configurable Discord Rich Presence buttons.
- Automatic Discord reconnection.
- System tray integration.
- Steam and custom executable launching.
- Optional automatic game launching and application closing.
- Automatic update checking.
- Silent vessel and artwork updates at startup and every six hours.
- Persistent settings and rotating application logs.

## Screenshots

<details>
<summary>View application screenshots</summary>

### General

<img src="images/general.png" alt="General Settings" width="750">

### Rich Presence

<img src="images/rich-presence.png" alt="Rich Presence Settings" width="750">

### Elite Dangerous

<img src="images/elite-dangerous.png" alt="Elite Dangerous Settings" width="750">

### About

<img src="images/about.png" alt="About EDRP" width="750">

</details>

## System Requirements

| Component | Requirement |
| --- | --- |
| Operating system | 64-bit Linux |
| Architecture | x86_64 |
| System libraries | glibc 2.38 or newer |
| Game | Elite Dangerous |
| Game launcher | Steam with Proton, or a compatible custom executable |
| Discord | Desktop client with Rich Presence support |
| Display server | Wayland or X11 |

The packaged application is built using Ubuntu 24.04 and tested on CachyOS with KDE Plasma and Wayland.

Other compatible Linux distributions may work but have not been individually tested.

## Installation

When Linux release packages are available, they can be obtained from the [Releases](https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases) page.

### AppImage

The AppImage is the simplest way to run EDRP without installing Python or its dependencies manually.

Make the downloaded AppImage executable:

```bash
chmod +x EDRP-*-x86_64.AppImage
```

Launch it:

```bash
./EDRP-*-x86_64.AppImage
```

If your distribution does not provide the required FUSE support, the AppImage can also be extracted and executed using:

```bash
./EDRP-*-x86_64.AppImage --appimage-extract-and-run
```

### Portable Archive

Extract the downloaded archive:

```bash
tar -xzf EDRP-*-x86_64.tar.gz
```

Launch the application:

```bash
./EDRP/edrp
```

Neither package requires root privileges to run.

## Usage

1. Open the Discord desktop application.
2. Launch EDRP.
3. Verify that your Elite Dangerous journal directory has been detected.
4. Launch Elite Dangerous through Steam or EDRP.
5. Enter the game.

Your Discord Rich Presence will update automatically as you play.

Odyssey activity names include **On Foot**, **In Concourse**, and **In Hangar**.
On Foot and In Concourse use dedicated artwork; In Hangar uses the current
known ship artwork. EDRP reads `Status.json` alongside your journal to distinguish
walking inside a hangar from sitting in a docked ship. If the on-foot station
area is not confirmed, the activity label is omitted rather than guessed.
When a ship is unknown (for example, a game session loaded directly on foot)
or an artwork file is unavailable, the default logo is used. The existing
Ship Icon setting controls all activity artwork.

Closing the EDRP window minimizes the application to the system tray when tray support is available. To exit completely, select **Quit** from the tray menu.

## Configuration

EDRP follows the XDG Base Directory specification for storing configuration and application state.

| Data | Default location |
| --- | --- |
| Settings | `~/.config/edrp/settings.json` |
| Logs | `~/.local/state/edrp/logs/` |
| Verified asset cache | `~/.local/share/edrp/assets/` |

Settings are stored separately from the executable and persist between application updates.

Vessel definitions and artwork update automatically from GitHub, independently of application releases. The verified assets are stored under `$XDG_DATA_HOME/edrp/assets` (default `~/.local/share/edrp/assets`). If an update fails or the network is unavailable, the last usable revision or the bundled assets remain available. Asset revisions are retained for recovery; the cache can be removed while EDRP is closed to restore the bundled baseline. EDRP checks at startup and every six hours, without dialogs or new settings.

## Development

### Prerequisites

- Git
- [uv](https://docs.astral.sh/uv/)
- Python 3.12, managed through uv

### Clone the repository

```bash
git clone https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux.git
cd Elite-Dangerous-Rich-Presence-Linux
```

### Install dependencies

```bash
uv sync --locked
```

### Run from source

```bash
uv run python -m elite_dangerous_rich_presence
```

### Code quality

Check the Python source code:

```bash
uv run ruff check .
```

Check formatting:

```bash
uv run ruff format --check .
```

## Building

### Standalone executable

Build a standalone Linux application using PyInstaller:

```bash
uv run pyinstaller --clean --noconfirm edrp-linux.spec
```

The executable and its dependencies will be generated in:

```text
dist/EDRP/
```

### Linux packages

The repository includes scripts for building AppImage and portable archive packages.

The recommended build environment uses Ubuntu 24.04 through Docker to improve compatibility across Linux distributions.

The Docker build requires Docker, the pinned AppImageTool binary and the pinned AppImage runtime. Their expected checksums and default locations are defined in `packaging/linux/build-docker.sh`.

```bash
bash packaging/linux/build-docker.sh
```

Generated packages are available in:

```text
build/ubuntu-workspace/dist/
```

The build also generates SHA-256 checksums for the packaged files.

## Known Limitations

- Native Steam and Discord installations have been tested. Flatpak and Snap configurations have not been fully verified.
- Multiplayer party tracking has not been fully tested with other players.
- Epic Games launcher integration is not tested.
- Some vessels and equipment may use fallback artwork.
- System tray behavior depends on desktop environment support.

## Contributing

Bug reports, feature requests and pull requests are welcome.

Please include your Linux distribution, desktop environment, application version and relevant logs when reporting an issue.

Remove any sensitive information from logs before sharing them publicly please.

## Credits

- [VeeLume](https://github.com/VeeLume) — Original developer.
- [Rejdesu](https://github.com/Rejdesu) — Linux port and continued development.
- [Elite Dangerous Assets](https://github.com/Venefilyn/EDAssets) — Original project asset resource.
- Frontier Developments — Elite Dangerous and associated artwork.

## Disclaimer

Elite Dangerous Rich Presence is an unofficial, third-party application and is not affiliated with, endorsed by, or supported by Frontier Developments.

Use of this software is entirely at your own risk. The developer and contributors are not responsible for any actions taken by Frontier Developments against users of this application, including account restrictions, suspensions, or bans.

## License

The application source code is distributed under the [MIT License](LICENSE).

Copyright (c) 2019 VeeLume.

Third-party libraries and game artwork remain subject to their respective licenses and usage terms.

### Artwork Attribution

Elite Dangerous Rich Presence was created using assets and imagery from Elite Dangerous, with the permission of Frontier Developments plc, for non-commercial purposes. It is not endorsed by nor reflects the views or opinions of Frontier Developments and no employee of Frontier Developments was involved in the making of it.

See [Artwork Sources](assets/README.md) for additional information.
