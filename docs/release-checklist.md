# Release checklist

Copy into the release PR or issue and tick each line.

## Before tagging

- [ ] The release gate passes: no parity gaps, and every flag that is on is `done` on every platform it lists.
- [ ] The version number is set once, for all platforms.
- [ ] The release notes are generated and read through.
- [ ] Models: the model list the app downloads points only at published, checksummed models.

## After CI builds the release

- [ ] `SHA256SUMS` matches every file, and `minisign -V` verifies `SHA256SUMS.minisig`.
- [ ] `gh attestation verify` passes for every file.
- [ ] The APK's signing certificate fingerprint matches the one in the README.

## Install over the previous version

- [ ] **Android, real phone:** the update installs over the previous release, and data and settings are kept.
- [ ] **Mac, real machine:** the new app replaces the old one in Applications, and Keychain access still works without a new prompt.
- [ ] **iPhone, sideloaded:** SideStore installs the new `.ipa` from the source file.

## Smoke test on each platform

- [ ] Fresh install: setup, then build the first issue.
- [ ] Read an article, save it, open the same-story sheet.
- [ ] Export a PDF to the default folder.
- [ ] The update check shows the new version on the previous release.
