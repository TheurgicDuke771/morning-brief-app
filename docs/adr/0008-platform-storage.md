# 0008. Each app uses its platform's own storage

- **Status:** accepted
- **Date:** 2026-12-31

## Context

The first plan had one SQL schema in `spec/schema/`, run by both apps and checked in CI. But each user's data stays on their own device, the apps never open each other's database, and nothing syncs in v1.

## Decision

- **Apple:** SwiftData, with settings in UserDefaults.
- **Android, and the v2 desktop app:** Room with Jetpack's bundled SQLite, with settings in DataStore.
- `spec/model/` describes the records and what they mean. It replaces `spec/schema/`.

Firebase was rejected: it would put reading history on a cloud service we run. SQLDelight was rejected: its advantage was compiling the shared SQL directly. Android's built-in SQLite was rejected: its version differs between phones.

## Consequences

- Each app owns its migrations and tests them.
- SQLite fixes on Android ship with our releases, so its version must be kept current.
- Storage rules stay in step through test cases, not through a schema check.
- SwiftData has no full-text search. v1 doesn't need it; Core Spotlight is an option later.
- Android's storage is a separate module, `:store`, because opening the database there needs Android code.
