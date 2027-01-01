# Changelog

All notable changes to the Linux edition of Elite Dangerous Rich Presence are documented in this file.

This project follows [Semantic Versioning](https://semver.org/). GitHub release notes mirror the corresponding entry in this changelog.

## [1.2.0] - 2027-01-01

A feature release introducing expanded Odyssey on-foot activities and improved Rich Presence detection.

### Added

- In Concourse and In Hangar activity states.
- Dedicated On Foot and In Concourse artwork.
- Current ship artwork for the In Hangar activity.
- Live `Status.json` monitoring for Odyssey activity detection.
- Regression tests for activity detection, artwork, and timer transitions.

### Improved

- Standardized Normal Space, Supercruise, and planetary activity names.
- Independent ship, suit, SRV, and taxi tracking.
- Activity timers for transitions between on-foot activities.

### Fixed

- Suit changes incorrectly overwriting the current ship.
- On-foot station locations incorrectly appearing as docked.
- Outdated status snapshots overriding journal transitions.
- Hangars incorrectly appearing as concourses.

### Documentation

- Added an unofficial application disclaimer to the README.

No configuration changes are required when upgrading from v1.1.0.

## [1.1.0] - 2026-12-31

A feature release introducing automatic vessel and artwork updates independently of application releases.

### Added

- Automatic vessel and artwork updates at startup and every six hours.
- Incremental asset downloads with SHA-256 integrity verification.
- Persistent asset caching with offline fallback.
- Automatic recognition of newly added vessels.
- Live Rich Presence and preview refresh following asset updates.
- Automated asset manifest publication.
- Regression tests for asset updates, caching, and integrity verification.

### Improved

- Reduced download sizes by reusing unchanged assets.
- Complete asset revisions are verified before activation.
- Vessel and artwork updates no longer require new application releases.

No configuration changes are required when upgrading from v1.0.2.

## [1.0.2] - 2026-12-31

A maintenance release expanding SRV artwork and introducing Rhino recognition.

### Added

- Scarab and Scorpion SRV artwork.
- Rhino SRV recognition and artwork.
- Regression tests for SRV recognition and artwork selection.

### Fixed

- Updated the hosted artwork reference to include the new SRV images.

No configuration changes are required when upgrading from v1.0.1.

## [1.0.1] - 2026-12-31

A maintenance release addressing Rich Presence issues after death and respawning.

### Added

- Rebuy Screen and Respawning activity states.
- Regression tests for death, respawning, party tracking, and session transitions.
- Automated Linux release workflow with package verification.
- Structured GitHub issue forms.

### Fixed

- Game mode, commander information, and party tracking disappearing after death.
- Insurance rebuy screen music incorrectly resetting the game session.
- Rich Presence settings failing to restore missing information after respawning.

No configuration changes are required when upgrading from v1.0.0.

## [1.0.0] - 2026-12-29

The initial release of the Linux edition of Elite Dangerous Rich Presence, based on the original application developed by [VeeLume](https://github.com/VeeLume).

### Added

- Native PySide6 desktop interface with a unified dark theme.
- Automatic Steam Proton journal discovery and manual journal selection.
- Live Discord Rich Presence preview.
- Session-based and activity-based elapsed timers.
- Two configurable Rich Presence buttons.
- Native Discord party size integration.
- System tray integration.
- Steam and custom executable launching.
- Automatic Discord reconnection.
- Application update checking with desktop notifications.
- Persistent settings, configuration recovery, and rotating logs.
- AppImage and portable archive packaging with SHA-256 checksums.

### Improved

- Redesigned Discord Rich Presence layout.
- Expanded vessel database and optimized ship artwork.
- Linux-compatible process detection.
- Journal monitoring and session lifecycle handling.
- Project documentation and build tooling.

### Known Limitations

- Flatpak and Snap compatibility requires additional testing.
- Multiplayer party tracking requires further verification.
- Epic Games launcher integration is not tested.
- Some vessels and equipment use fallback artwork.
- System tray functionality depends on desktop environment support.

See the [installation and configuration instructions](https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/blob/v1.0.0/README.md) for additional information.

[1.2.0]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.2.0
[1.1.0]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.1.0
[1.0.2]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.0.2
[1.0.1]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.0.1
[1.0.0]: https://github.com/Rejdesu/Elite-Dangerous-Rich-Presence-Linux/releases/tag/v1.0.0
