# Apple apps (iOS and macOS)

Swift and SwiftUI. One Xcode project with an iOS target and a macOS target, plus Swift packages for the logic.

| Part | What | Status |
|---|---|---|
| `BriefCore/` | pure logic (module "core"): dedup, ranking, learning, issue rules | started |
| `BriefData/` | service clients and feed parsing; also builds on Linux | milestone 2 |
| `BriefStore/` | SwiftData and settings | milestone 2 |
| `BriefML/` | model module | milestone 4 |
| `MorningBrief.xcodeproj` | the iOS and macOS apps | created in Xcode in milestone 1 |

```sh
cd BriefCore && swift test
```

`BriefCore` builds with the Swift command-line tools. The app targets need Xcode 27.
