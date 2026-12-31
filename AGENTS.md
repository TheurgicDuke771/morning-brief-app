# Instructions for coding agents

This repo holds two native apps that must behave the same: `apple/` (Swift, SwiftUI; iOS and macOS) and `android/` (Kotlin, Jetpack Compose). They share no code. They share `spec/`, which is the source of truth. `tools/` is Python for development only and never ships.

Read [docs/ENGINEERING.md](docs/ENGINEERING.md) before changing behaviour, and [docs/PLAN.md](docs/PLAN.md) for what the app does.

## Rules

1. **Spec first.** A behaviour change starts in `spec/`: add or change test cases in `spec/fixtures/`, and constants, flags, data model or copy if needed. Then run `uv run mb codegen` in `tools/`.
2. **Keep the apps in step.**
   - After changing behaviour in one app, either port it to the other app in the same session, or update that feature's status in `spec/features.yaml` and say clearly that the other app still needs it.
   - Never mark a platform `done` unless its test cases pass.
3. **Same shape, same names.**
   - Both apps have the modules core, data, store, ml, platform and ui.
   - Types and functions keep the same names in both. When adding or renaming one, update [docs/glossary.md](docs/glossary.md).
4. **`core` is pure.**
   - No UI, network, disk, system clock, time zone, locale or random source. They're all passed in.
   - Sorts need a full tie-break. Use the seeded generator and the hash function named in the spec.
   - On Android, `core`, `data` and `ml` are plain Kotlin/JVM modules with no `android.*` imports.
5. **Generated files** carry a "generated, do not edit" header. Change the source in `spec/` and regenerate instead.
6. **Privacy.**
   - No analytics, crash-reporting or ad SDKs.
   - No network calls outside the allowlist in the engineering guide.
   - Credentials only in the Keychain or the Android Keystore.
   - Never log credentials or article text.
7. **Dependencies.**
   - Permissive licences only (MIT, Apache-2.0, BSD, ISC, Zlib, MPL-2.0).
   - Add each new one to [docs/dependencies.md](docs/dependencies.md).
   - Don't copy code from GPL, AGPL or LGPL projects.
8. **No LLM features.** The app never generates text. Everything shown comes from the source.

## Before saying a change is done

Run the checks for every area you touched:

| Area | Command |
|---|---|
| `tools/` or `spec/` | `cd tools && uv run mb check` (lint, types, tests, spec validation, codegen up to date) |
| `apple/BriefCore` | `cd apple/BriefCore && swift test` |
| `android/core` | `cd android && ./gradlew :core:test` |

If a command can't run in your environment, say so, rather than reporting the change as tested.

## Commits

Keep each commit and PR small and single-purpose: one feature, fix or tooling change. Every commit must build and pass its area's tests on its own. Pin versions and commit lock files, so a build can be repeated. Split a cross-platform feature into spec, Apple and Android changes.

Conventional Commits with a scope: `feat(apple):`, `fix(android):`, `feat(spec):`, `chore(tools):`, `docs:`. Commit only when asked. Never commit secrets, keystores or signing certificates.

Each area has its own `AGENTS.md` with details: [apple/](apple/AGENTS.md), [android/](android/AGENTS.md), [spec/](spec/AGENTS.md), [tools/](tools/AGENTS.md).
