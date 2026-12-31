# 0006. Release files on GitHub, no app stores

- **Status:** accepted
- **Date:** 2026-12-31

## Context

There is no Apple or Google developer account. Apple has no hobbyist or open-source program, and its fee waiver is for organisations only.

## Decision

Releases are GitHub Release files built and signed by CI: an APK signed with the same key every release, a `.dmg` whose app is signed with the same self-signed certificate every release, and an unsigned `.ipa` for SideStore or AltStore. Each release has `SHA256SUMS`, a minisign signature and GitHub build attestations.

## Consequences

Android installs and updates normally. Mac users click Open Anyway once. iPhone is sideload-only, with a 7-day refresh. There are no store crash reports, so Settings has Copy diagnostics. Register with Google's developer verification before its global rollout (January 2027).
