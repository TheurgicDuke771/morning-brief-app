# apple: instructions for agents

- **Swift 6, strict concurrency.** SwiftUI for UI.
- **`BriefCore` is pure:** standard library and Foundation value types only (no networking, file access, `Date()` or `Locale.current`), and no UIKit, AppKit or SwiftUI. Time, time zone, locale and random seeds are parameters.
- **Same names as the Android app** for types and functions (see `docs/glossary.md`).
- **Test cases** in `spec/fixtures/` are read straight from the repo by `BriefCoreTests`; don't copy them into the package.
- **Generated files** live in `BriefCore/Sources/BriefCore/Generated/` and `MorningBrief/Generated/` and are never edited by hand.
- **No text in views:** add it to `spec/strings/en.yaml`, run `mb codegen`, and use its generated name, such as `Text(.appName)`.
- **Run before saying you're done:** `cd apple/BriefCore && swift test`. If you changed the app or the project, also build both schemes (commands in [README.md](README.md)).
- **The Xcode project** lists no source files: `MorningBrief/` is a synchronised folder shared by both targets. Never commit a signing team.
- **Formatting:** swift-format, for linting too, once it's set up in CI.
