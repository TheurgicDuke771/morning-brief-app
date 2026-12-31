# 0008. Each app uses its platform's own storage

- **Status:** accepted
- **Date:** 2026-12-31

## Context

The first plan had one SQL schema in `spec/schema/`, run by both apps and checked in CI. But each user's data stays on their own device, the apps never open each other's database, and nothing syncs in v1.

## Decision

- **Apple:** SwiftData, with settings in UserDefaults.
- **Android:** Room on the built-in SQLite, with settings in DataStore. The v2 desktop app uses Room with a bundled SQLite.
- `spec/model/` describes the records and what they mean. It replaces `spec/schema/`.

Firebase was rejected: it would put reading history on a cloud service we run. SQLDelight was rejected: its advantage was compiling the shared SQL directly.

## Consequences

- Each app owns its migrations and tests them.
- Storage rules stay in step through test cases, not through a schema check.
- SwiftData has no full-text search. v1 doesn't need it; Core Spotlight is an option later.
- Android's storage is a separate module, `:store`, because the built-in SQLite can only be used from Android code.
