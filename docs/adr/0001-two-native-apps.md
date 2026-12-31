# 0001. Two native apps, no shared runtime code

- **Status:** accepted
- **Date:** 2026-12-31

## Context

The app must run on iPhone, Mac and Android. The options were a shared Kotlin Multiplatform engine (full or logic-only), a Swift engine using the Swift SDK for Android, a Python engine embedded in the apps, or separate native apps.

## Decision

Two fully native apps: Swift and SwiftUI for iOS and macOS, Kotlin and Jetpack Compose for Android. They share no runtime code. `spec/` (test cases, constants, flags, schema, copy) is the source of truth, and both apps' CI must pass it.

## Consequences

Builds stay simple and each app is fully idiomatic, with no bridge between languages. The logic is written twice, so the shared test cases, the determinism rules and nightly differential tests are required, not optional. Each feature lands in both apps.
