# 0007. Native design style on each platform

- **Status:** accepted
- **Date:** 2026-12-31

## Context

Buttons, bars and controls could follow one custom style everywhere or each platform's own.

## Decision

Liquid Glass on iOS and macOS (required when building with Xcode 27) and Material 3 Expressive on Android. The content keeps the paper's own type and colours on every platform. Material You dynamic colour is off.

## Consequences

Each app feels native. The newspaper look comes from the content, not the chrome.
