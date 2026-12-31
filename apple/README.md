# Apple apps (iOS and macOS)

Swift and SwiftUI. One Xcode project with an iOS target and a macOS target, plus Swift packages for the logic.

| Part | What | Status |
|---|---|---|
| `BriefCore/` | pure logic (module "core"): dedup, ranking, learning, issue rules | started |
| `BriefData/`, `BriefML/` | data and model modules | milestone 2 and 4 |
| `MorningBrief.xcodeproj` | the iOS and macOS apps | created in Xcode in milestone 1 |

```sh
cd BriefCore && swift test
```

`BriefCore` builds with the Swift command-line tools. The app targets need Xcode 27.
