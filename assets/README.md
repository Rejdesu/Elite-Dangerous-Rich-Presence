# Artwork and Attribution

Elite Dangerous Rich Presence was created using assets and imagery from Elite Dangerous, with the permission of Frontier Developments plc, for non-commercial purposes. It is not endorsed by nor reflects the views or opinions of Frontier Developments and no employee of Frontier Developments was involved in the making of it.

## Sources

- [Elite Dangerous](https://www.elitedangerous.com/)
- [Elite Dangerous Wiki](https://elite-dangerous.fandom.com/)

## Copyright

Elite Dangerous and associated game artwork are the property of Frontier Developments plc and their respective rights holders.

The images have been resized, cropped, and optimized for use with Discord Rich Presence.

## Licensing

The repository's MIT license applies to the software and does not grant rights to third-party artwork.

Artwork remains subject to the applicable rights holders' permissions and usage terms.

## Media Usage Policy

[Elite Dangerous Media Usage Rules](https://forums.frontier.co.uk/threads/elite-dangerous-media-usage-rules.510879/)

## Activity artwork

`assets/ships/on_foot.webp` and `assets/ships/concourse.webp` are 360 x 360 WebP
images supplied by the maintainer for the corresponding activities. They use
the same verified asset manifest and update mechanism as ship artwork.
Hangar presence uses the current known ship image. The same artwork usage
and attribution requirements apply.

## Publishing vessel assets

1. Add or replace WebP artwork in `assets/ships/` and update `elite_dangerous_rich_presence/vessels.json` if needed.
2. Commit and push the asset changes to `master` through your usual review process.
3. The **Validate and publish asset manifest** workflow validates the data, computes SHA-256 checksums, and publishes an incremented `assets/manifest.json` referencing the exact asset commit. It does not build or publish application packages.

The manifest is generated, not hand-edited. Do not decrement its revision or change the contents of an existing revision. To roll back artwork, revert the asset changes in a new commit; the workflow publishes another revision. If publication fails, rerun the workflow manually on `master`. Wait for it to succeed before building a new application release. For local verification run `python scripts/generate_asset_manifest.py --verify`.

For a draft application package, the manifest and the referenced source assets must match. The application uses HTTPS and file hashes to check integrity, not independent cryptographic signatures. The repository is the trust source.
