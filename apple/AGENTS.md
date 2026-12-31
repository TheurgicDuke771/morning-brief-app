# apple: instructions for agents

- **Swift 6, strict concurrency.** SwiftUI for UI.
- **`BriefCore` is pure:** standard library and Foundation value types only (no networking, file access, `Date()` or `Locale.current`), and no UIKit, AppKit or SwiftUI. Time, time zone, locale and random seeds are parameters.
- **Same names as the Android app** for types and functions (see `docs/glossary.md`).
- **Test cases** in `spec/fixtures/` are read straight from the repo by `BriefCoreTests`; don't copy them into the package.
- **Generated files** live in `Sources/BriefCore/Generated/` and are never edited by hand.
- **Run before saying you're done:** `cd apple/BriefCore && swift test`.
- **Formatting:** swift-format; lint with SwiftLint once they're set up in CI.
