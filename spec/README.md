# spec

The shared source of truth for both apps. Behaviour is defined here first, then implemented in `apple/` and `android/`.

| File | What it holds | Used by |
|---|---|---|
| `features.yaml` | every feature: ID, test cases, platforms, status per platform | CI parity check, release gate |
| `constants.yaml` | weights, limits, defaults, topic list | generated into `SpecConstants.swift` and `SpecConstants.kt` |
| `flags.yaml` | build-time feature flags | generated into `Flags.swift` and `Flags.kt` |
| `model/` | description of the stored data; no shared database schema | read when writing each app's storage |
| `strings/` | English UI copy, with platform overrides | generated string catalogues |
| `fixtures/` | test cases: input and expected output | both apps' test runners |
| `licence-exceptions.yaml` | dependencies allowed despite failing the licence check, with reasons | licence check |

How it all fits together is in [docs/ENGINEERING.md](../docs/ENGINEERING.md).
