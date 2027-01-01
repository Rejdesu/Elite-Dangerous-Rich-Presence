# Changelog

All notable changes to the Linux edition of Elite Dangerous Rich Presence are documented in this file.

This project follows [Semantic Versioning](https://semver.org/).

## [1.2.0] - 2027-01-01

### Added

- Dedicated In Concourse and In Hangar presence states.
- Custom On Foot and In Concourse artwork, with current ship artwork in hangars.
- Live Status.json monitoring for Odyssey on-foot activities.
- Regression tests for on-foot detection, artwork, and timer transitions.

### Changed

- Renamed Normal Space to In Normal Space.
- Renamed Supercruise to In Supercruise.
- Renamed On Planet to On Foot.
- Separated ship, suit, and SRV tracking.
- Documented the application's unofficial status and account enforcement disclaimer in the README.

### Fixed

- Prevented suit changes from overwriting the current ship.
- Correctly recognize on-foot station locations even when reported as docked.
- Ignore stale on-foot status snapshots after journal transitions.
- Prioritize hangar detection when Odyssey reports both hangar and social space flags.

## [1.1.0] - 2026-12-31

### Added

- Automatic vessel and artwork updates at startup and every six hours.
- Incremental asset downloads with SHA-256 integrity verification.
- Atomic asset revision activation.
- Persistent asset caching with offline fallback.
- Automatic recognition of newly added vessels.
- Live Rich Presence and preview refresh following asset updates.
- Automated asset manifest publication.
- Regression tests for asset updates, caching, and integrity verification.

### Changed

- Vessel and artwork updates are now independent of application releases.
- Unchanged assets are reused to reduce download sizes.

## [1.0.2] - 2026-12-31

### Added

- Scarab and Scorpion SRV artwork.
- Rhino SRV recognition and artwork.
- Regression tests for SRV recognition and artwork selection.

### Fixed

- Use the artwork revision containing the new SRV images for Discord Rich Presence.

## [1.0.1] - 2026-12-31

### Fixed

- Preserve game mode, commander information, and party tracking after death and respawning.
- Prevent insurance rebuy screen music from being mistaken for a return to the main menu.
- Restore Rich Presence setting behavior after respawning.

### Added

- Rebuy Screen and Respawning activity states.
- Regression tests for death, respawning, party tracking, and session transitions.

## [1.0.0] - 2026-12-29

Initial release of the Linux edition, based on the original Elite Dangerous Rich Presence project by VeeLume.

### Added

- Native Linux desktop interface using PySide6.
- Automatic Steam Proton journal discovery across multiple Steam libraries.
- Manual journal directory selection.
- Linux-compatible game and launcher process detection.
- Steam and custom executable launching.
- Native system tray integration.
- Live Discord Rich Presence preview.
- Session-based and activity-based elapsed timers.
- Two configurable Rich Presence buttons.
- Native Discord party size integration.
- Automatic Discord reconnection.
- Automatic update checking with desktop notifications.
- XDG-compliant configuration and log directories.
- Atomic settings storage and configuration recovery.
- Rotating application logs.
- Standalone Linux executable packaging.
- AppImage and portable archive packaging.
- Ubuntu-based Docker build environment.
- Automated package generation and SHA-256 checksums.

### Changed

- Replaced the Flet interface with a redesigned Qt desktop application.
- Introduced a unified dark theme and sidebar navigation.
- Redesigned Overview, General, Rich Presence, Elite Dangerous and About pages.
- Added animated connection and game status indicators.
- Redesigned the Discord Rich Presence layout.
- Improved game mode and party tracking.
- Updated the vessel database and introduced optimized ship artwork.
- Improved journal monitoring and session lifecycle handling.
- Standardized Python formatting and linting using Ruff.
- Rewrote project documentation and updated application screenshots.
- Established independent versioning for the Linux edition.

### Fixed

- Windows-specific process detection and journal path incompatibilities.
- Discord connection recovery following client restarts.
- Shared asynchronous event loop shutdown handling.
- Missing and invalid configuration path recovery.
- Rich Presence clearing when the game session ends.
- Application startup behavior when system tray support is unavailable.

### Known Limitations

- Flatpak and Snap compatibility has not been fully verified.
- Multiplayer party tracking requires additional real-world testing.
- Epic Games launcher integration is not tested.
- Some vessels and equipment use fallback artwork.
- System tray functionality depends on desktop environment support.

[1.2.0]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.2.0
[1.1.0]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.1.0
[1.0.2]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.0.2
[1.0.1]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.0.1
[1.0.0]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.0.0
