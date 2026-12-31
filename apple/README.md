# Apple apps (iOS and macOS)

Swift and SwiftUI. One Xcode project with an iOS target and a macOS target, plus Swift packages for the logic.

| Part | What | Status |
|---|---|---|
| `BriefCore/` | pure logic (module "core"): dedup, ranking, learning, issue rules | started |
| `BriefData/` | service clients and feed parsing; also builds on Linux | milestone 2 |
| `BriefStore/` | SwiftData and settings | milestone 2 |
| `BriefML/` | model module | milestone 4 |
| `MorningBrief.xcodeproj` | the apps: target `MorningBrief` for iPhone and iPad, `MorningBriefMac` for Mac | started: an empty first screen |
| `MorningBrief/` | source files of both apps | started |

```sh
cd BriefCore && swift test            # logic tests
open MorningBrief.xcodeproj           # pick a scheme, then Run
```

Build both apps from the command line, as CI does:

```sh
xcodebuild build -project MorningBrief.xcodeproj -scheme MorningBrief -destination 'generic/platform=iOS Simulator' -quiet
xcodebuild build -project MorningBrief.xcodeproj -scheme MorningBriefMac -destination 'generic/platform=macOS' -quiet
```

- **Files:** Xcode follows the `MorningBrief/` folder, so a new Swift file joins both apps without a change to the project file. Use `#if os(macOS)` for small differences.
- **Signing:** neither build needs an Apple account. To run on a real iPhone or iPad, choose your own team in Xcode, and don't commit that change.
- **Text** comes from `spec/strings/en.yaml` through `mb codegen`. Xcode makes a name for each key, so `article_font.title` is `Text(.articleFontTitle)`, and a wrong name doesn't compile. Don't edit `Generated/Localizable.xcstrings` in Xcode.
- **Warnings** in the app code are errors.
- **App icon:** `MorningBrief/AppIcon.icon`, which opens in Icon Composer (part of Xcode). Three drawings in layers, with light and dark colours. The letters are outlines from the masthead's font, UnifrakturCook.

`BriefCore` builds with the Swift command-line tools. The app targets need Xcode 27.
