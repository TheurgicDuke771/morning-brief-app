# Morning Brief

A daily, finite news issue built on your own device from your own feeds and read-later list. Native apps for iPhone, Mac and Android.

The app gathers stories from your feed service (FreshRSS, Miniflux, Inoreader, Feedbin or plain RSS) and your read-later service (Readeck, Wallabag, Karakeep, Instapaper, Raindrop.io). It removes duplicates, including the same story in two languages. It then picks a short issue, either with rules or with a small embedding model that runs on the device and learns from your ratings.

There's no server, no account and no analytics. Every word shown comes from the source: nothing is generated.

It is the app version of [morning-brief](https://github.com/TheurgicDuke771/morning-brief), which builds a newspaper-style PDF on a home server.

> **Status:** planning. Nothing is ready to install yet.

## Install

Releases will be published as files on GitHub Releases, not in the app stores:

| Platform | File | Notes |
|---|---|---|
| Android | signed `.apk` | updates install over the previous version |
| macOS | `.dmg` | open once with System Settings › Privacy & Security › Open Anyway |
| iPhone | `.ipa` | sideload with SideStore or AltStore using your own Apple ID |

Each release has a `SHA256SUMS` file with a minisign signature, plus a GitHub build attestation for every file. See [docs/ENGINEERING.md](docs/ENGINEERING.md#releases-cd).

## Repo layout

```
apple/     iOS and macOS app (Swift, SwiftUI); BriefCore is the logic package
android/   Android app (Kotlin, Jetpack Compose); core is the logic module
spec/      the shared source of truth: features, constants, flags, schema, copy, test cases
tools/     Python, development only: code generation, test cases, model preparation
docs/      plan, engineering guide, decision records
```

The two apps share no code. They share `spec/`, and CI checks both against it.

## Docs

- [Plan](docs/PLAN.md): what the app does and why
- [Engineering](docs/ENGINEERING.md): how the two apps are kept in step, CI, releases
- [Decision records](docs/adr/)
- [Contributing](CONTRIBUTING.md)

## Licence

[MIT](LICENSE). Third-party components and credits are in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md). Models downloaded by the app have their own licences, listed in the app's About & privacy screen.
