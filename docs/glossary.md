# Glossary

The names both apps use for the same thing. When you add or rename a module, type or function in one app, change it in the other and here.

## Modules

| Module | Apple | Android |
|---|---|---|
| core | `BriefCore` (Swift package target) | `:core` (Kotlin/JVM module) |
| data | `BriefData` | `:data` |
| store | `BriefStore` | `:store` (Kotlin Multiplatform: Android and desktop) |
| ml | `BriefML` | `:ml` |
| platform | in the app target | `:platform` (Android library) |
| ui | in the app target | `:app` |

## Types and functions

| Name | What it is | Spec |
|---|---|---|
| `SplitMix64` | the seeded random generator for surprise picks | F-001, `spec/fixtures/rng/` |
| `Article` | one normalised item from any source | PLAN, "Processing pipeline" step 1 |
| `StoryGroup` | one chosen article plus the other sources for the same story | PLAN, step 3 |
| `Issue` | one day's issue: sections, stories, reading time | PLAN, "Issue structure" |
| `IssueBuilder.build` | turns candidates, settings, learned state and the time into an `Issue` | F-008 |
| `Deduper.group` | builds story groups (L0 to L2) | F-002 to F-004 |
| `Scorer.score` | the score formula | F-005 |
| `Learner.update` | updates learned state from ratings (v1.1) | F-011, F-012 |
| `AppContainer` | builds the long-lived objects at launch and passes them on | ENGINEERING, "Wiring" |
| `Embedder` | turns text into a vector; one per model | PLAN, "Pickers and models" |
| `Picker` | `RulesPicker` or `EmbeddingPicker` | PLAN, "Pickers and models" |
