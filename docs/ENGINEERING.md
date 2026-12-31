# Engineering: keeping two native apps in step

The Morning Brief app is two separate codebases: Swift for iOS and macOS, Kotlin for Android. Nothing runs shared code. This document sets out how we stop them drifting apart: what is shared and how, the rules both codebases follow, how CI checks them, and how releases go out.

The product plan is in [PLAN.md](PLAN.md). This document covers how the code is built and maintained.

## Principles

1. **The spec comes first.** Behaviour is defined once, in `spec/`, as data and test cases. Code in either app is an implementation of the spec, never the source of truth.
2. **Share data, not code.** Anything that can be a file is a file: constants, defaults, the description of the data model, English UI copy, model description files. Both apps generate or load their copy from it.
3. **Same shape in both apps.** The same modules, type names and function names, so a change in one app maps line by line to the other.
4. **Predictable by construction.** The issue-building logic gives the same output for the same input, in both apps, on every run.
5. **CI enforces it.** No rule in this document relies on someone remembering it.

## Repo layout

```
apple/        one Xcode project: iOS (iPhone and iPad) and macOS app targets
  BriefCore/    Swift package: pure logic, no UI, no network, no disk
android/      Gradle project
  core/         pure Kotlin/JVM module: same logic, same rule
spec/         the shared source of truth
  features.yaml   every feature, its test cases and its status per platform
  constants.yaml  weights, quotas, defaults, topic list, settings keys
  flags.yaml      build-time feature flags
  model/          description of the stored data (no shared database schema)
  strings/        English UI copy, with platform overrides
  fixtures/       test cases: input JSON and expected output JSON
  licence-exceptions.yaml  dependencies allowed despite the licence check, with reasons
tools/        Python, development only, never ships (uv project; `mb` command line)
docs/         PLAN.md, ENGINEERING.md, glossary, dependencies, release checklist
  adr/          short decision records (one file per decision)
.github/      CI workflows, issue and PR templates, Renovate config
AGENTS.md     working rules for coding agents; each area has its own
CLAUDE.md     imports AGENTS.md, plus Claude-specific notes
```

## Tech stack

The rule: use the platform's own option where there is one. Where a choice isn't the platform's own, or there were real alternatives, the reason is in the cell. **NA** means not applicable. Windows and Linux are v2.

| Area | iPhone and iPad | Mac | Android | Windows (v2) | Linux (v2) | Development |
|---|---|---|---|---|---|---|
| Language | Swift 6.4 | Swift 6.4 | Kotlin 2.5 | Kotlin: reuses Android's code | Kotlin: reuses Android's code | Python 3.13: the newest version every model tool supports |
| Build tools | Xcode 27, Swift packages | Xcode 27, Swift packages | Android Studio, Gradle, JDK 25 (LTS); compiled code targets Java 17, so newer library calls that phones lack don't compile | Gradle, Compose Multiplatform | Gradle, Compose Multiplatform | uv: one tool for Python, libraries and the lock file |
| Minimum OS | iOS and iPadOS 26: first with Liquid Glass, so no second design | macOS 26: same reason; also the last release for Intel Macs | Android 10 (API 29): saves PDFs to Downloads with no permission | decided in v2 | decided in v2 | NA |
| UI | SwiftUI, Liquid Glass; three columns on a wide iPad | SwiftUI, Liquid Glass, three columns | Jetpack Compose, Material 3 Expressive | Compose, styled like Fluent: WinUI 3 would mean a third copy of the logic | Compose, styled like GNOME: GTK would mean another copy of the logic | NA |
| App state | Observation | Observation | ViewModel, StateFlow, coroutines | StateFlow, coroutines | StateFlow, coroutines | NA |
| Wiring | hand-written `AppContainer`, SwiftUI environment | same as iPhone | hand-written `AppContainer`: a dozen services don't need Hilt, which also can't be used in the JVM modules | same as Android | same as Android | NA |
| Networking | URLSession | URLSession | OkHttp: `HttpURLConnection` is clumsy; OkHttp runs in the JVM modules too | OkHttp | OkHttp | NA |
| JSON | Codable | Codable | kotlinx.serialization: Kotlin's own, checked at compile time | kotlinx.serialization | kotlinx.serialization | standard library |
| Feeds and OPML | own parser on `XMLParser`: feed libraries differ on odd feeds; ours pass the same test cases | same as iPhone | own parser on the JDK's SAX parser: same reason | same as Android | same as Android | feed test cases |
| Database | SwiftData | SwiftData | Room with Jetpack's bundled SQLite: the same version on every phone, and Google's recommendation | same as Android | same as Android | data model description in `spec/model/` |
| Settings | UserDefaults | UserDefaults | DataStore | DataStore | DataStore | default values in `spec/` |
| Credentials | Keychain | Keychain | Android Keystore | Credential Manager | Secret Service (libsecret) | NA |
| Background work | `BGTaskScheduler` | `NSBackgroundActivityScheduler` | WorkManager | decided in v2 | decided in v2 | NA |
| Full text | Readability.js in `WKWebView`: no public system API extracts an article | same as iPhone | Readability.js in the system WebView: same script as Apple, so the same article text | Readability4J: Compose desktop has no system web view | Readability4J: same reason | NA |
| Reader | `WKWebView` | `WKWebView` | system WebView | decided in v2 | decided in v2 | NA |
| PDF export | `WKWebView.createPDF`, to Files | `WKWebView.createPDF`, to Downloads | WebView through `PrintDocumentAdapter`, to Downloads | decided in v2 | decided in v2 | page sizes in `spec/` |
| Images | URLSession, `URLCache` | URLSession, `URLCache` | Coil 3: Compose has no web image loader | Coil 3 | Coil 3 | NA |
| Models | ONNX Runtime, using Core ML: one model format on every platform ([ADR 0002](adr/0002-onnx-runtime.md)) | same as iPhone | ONNX Runtime: same reason | ONNX Runtime (Java) | ONNX Runtime (Java) | PyTorch, transformers, optimum: Hugging Face's own route to ONNX |
| Localisation | String Catalog, Foundation formatters | same as iPhone | string resources, `android.icu` formatters | decided in v2 | decided in v2 | English source in `spec/strings/` |
| Logging | OSLog | OSLog | Logcat | JDK logging | JDK logging | NA |
| Unit tests | Swift Testing | Swift Testing | JUnit 6, kotlin-test: the standard JVM tools | JUnit 6 | JUnit 6 | pytest; hypothesis for random inputs |
| UI tests | XCUITest | XCUITest | Compose UI tests | Compose UI tests | Compose UI tests | NA |
| Screenshot tests | swift-snapshot-testing: Xcode has no screenshot comparison; never shipped | same as iPhone | Compose Preview Screenshot Testing: Google's own | NA | NA | NA |
| Lint and format | swift-format: included with Xcode | swift-format | Android Lint; ktlint, because Kotlin has no official command-line formatter | ktlint | ktlint | ruff, pyright |
| Test servers | shared | shared | shared | shared | shared | Docker: FreshRSS, Miniflux, Readeck, Wallabag, Karakeep |

Packaging and updates are under [Releases](#releases-cd).

**Python stays on 3.13** until the model tools support something newer. In December 2026 `onnxruntime-extensions` had no build for a later version. Renovate is set not to propose one.

### Wiring: `AppContainer`

Each app has one `AppContainer`, created at launch. It builds the long-lived objects (database, HTTP client, service clients, embedder) and passes them on through constructors. On Android it supplies the ViewModels; on Apple, SwiftUI's environment hands it to the views. Tests pass in fakes the same way, such as a fixed clock. If the wiring outgrows this, Hilt is Google's own next step on Android.

### Storage

The two apps never open each other's database, so they share a description of the data ([spec/model/](../spec/model/README.md)), not a schema. See [ADR 0008](adr/0008-platform-storage.md).

- **Apple, `BriefStore`:** SwiftData and UserDefaults. It is separate from `BriefData` because SwiftData exists only on Apple systems, and `BriefData` must build on Linux for the Docker tests. Article HTML uses `@Attribute(.externalStorage)`, which keeps it out of the database rows.
- **Android, `:store`:** Room and DataStore. It is a Kotlin Multiplatform module with an Android part and a desktop part, because opening the database on Android needs Android code. The entities and queries are common to both.
- **Migrations:** each app has its own (SwiftData versioned schemas, Room migrations), and every change to a stored type comes with a migration test.
- **SQLite on Android is bundled** (`BundledSQLiteDriver`). The built-in version depends on the phone's Android version, so bugs could appear on some phones only. Bundling also means tests on a computer use the same SQLite as the phone. The cost is a slightly larger app, and SQLite fixes reach users through our releases.

### Localisation

- Dates, relative times, numbers, lists, plurals and right-to-left layout come from each platform's own formatters and resources. We write none of our own.
- `core` never formats text for display. It returns values, and `ui` formats them.
- `spec/strings/en.yaml` generates each platform's native string files. When translations are added after v1, translators should work in those native files, and the generator then stops writing them.

## How features stay in sync

### The feature registry

`spec/features.yaml` lists every feature with an ID, its test cases, and its status on each platform:

```yaml
- id: F-014
  name: No repeats across days, except "Update"
  fixtures: [repeats/*]
  platforms: [apple, android]        # or just one, for platform-only features
  status: { apple: done, android: in-progress }
  since: 1.2.0
```

A platform-only feature lists one platform: for example the Mac and iPad three-column layout, or Android's Material You opt-out. Everything else lists both.

### The life of a feature

1. **Issue.** Open a GitHub issue from the feature template. It gets an ID and one checkbox per platform.
2. **Spec PR.** Add the registry entry with status `planned`, the test cases, and any new constants, data model change or copy. This merges first. Test cases for features a platform hasn't built yet are skipped on that platform, so `main` stays green.
3. **Platform PRs, in either order.** Each implements the feature and sets its own platform's status to `done`. Once a status says `done`, CI runs that feature's test cases on that platform and they must pass.
4. **Release gate.** A release fails if any feature listed for both platforms is `done` on one and not the other, unless it is behind a flag that is off in that release (see below).

A behaviour change works the same way: change the test cases first, mark the feature `in-progress` on both platforms, then update each app.

### Feature flags

Flags are local and decided at build time. There is no remote config, because the app makes no calls home. They live in `spec/flags.yaml` and are generated into both apps. A half-finished feature can merge into one app with its flag off, and the release gate checks that every flag turned on in a release is `done` on every platform it lists.

### What is generated from `spec/`

| Source | Apple output | Android output |
|---|---|---|
| `constants.yaml` | `SpecConstants.swift` | `SpecConstants.kt` |
| `flags.yaml` | `Flags.swift` | `Flags.kt` |
| `strings/en.yaml` | `Localizable.xcstrings` | `res/values/strings.xml` |
| `fixtures/**/*.json` | bundled into BriefCore tests | bundled into core tests |

The generator is `tools/src/mbtools/codegen.py`; run it with `mb codegen`. Generated files are committed. CI regenerates them and fails if anything differs, including a hand edit. Android's string file is generated once its app module exists. On Apple, Xcode makes a checked name for each text: `app.name` is `Text(.appName)`.

Names match in both languages: `issue.reading_minutes` becomes `SpecConstants.Issue.readingMinutes` in Swift and in Kotlin.

### How test cases run

Each app has one test runner that loads every case for that platform's `done` features:

- **Input:** feed items, settings, learned state, the current time and time zone, and precomputed embeddings. With embeddings supplied, the logic tests don't need a model.
- **Output:** the issue (sections, story IDs in order, the "Update" marks, same-story groups) and the updated learned state, written as JSON.
- **Comparison:** one comparer, `tools/compare`, used by both apps. Exact match for IDs and order, and a stated tolerance for floating-point values such as learned weights.

Only the pure logic modules (`BriefCore`, `core`) are tested this way. They run as plain Swift and JVM tests, with no simulator or emulator, so they take seconds.

### Differential testing (nightly)

A test case only checks what someone thought to write down. Every night, `tools/difftest` generates a few hundred random but realistic inputs: odd URLs, near-duplicates, mixed languages, clock edge cases. It runs both apps' logic on them and diffs the two outputs. Any difference becomes a new test case once the correct behaviour is settled.

## Guardrails in the code

### Same shape

Both apps use the same modules:

| Module | Contents | May depend on |
|---|---|---|
| core | dedup, ranking, learning, issue rules, URL cleanup | standard library only |
| data | service clients, feed parsing, write-back | core |
| store | database and settings | core |
| ml | the embedder (ONNX Runtime), model download | core |
| platform | Keychain or Keystore, background work, PDF export, file access | core |
| ui | SwiftUI or Compose screens | all of the above |

- The build enforces the boundaries: Swift package targets on Apple, Gradle modules on Android. `core` cannot import UIKit, Foundation networking, Android SDK classes or a database.
- On Android, `core`, `data` and `ml` are plain Kotlin/JVM Gradle modules, not Android library modules, so they can't import `android.*` at all. Networking uses OkHttp, which runs there too. `store` is a Kotlin Multiplatform module with an Android and a desktop part (see "Storage"). This keeps the v2 Windows and Linux app, which reuses these modules, mostly a UI job. Anything Android-specific (Keystore, WorkManager, MediaStore) lives in `platform`.
- Types and functions keep the same names in both apps (`IssueBuilder.build`, `Deduper.group`, `Learner.update`), listed in `docs/glossary.md`. When a name changes, it changes in both.

### Determinism rules for `core`

- **Time and randomness:** never read the system clock, time zone, locale or a random source. All of them are passed in.
- **Surprise picks:** chosen with a seeded generator (SplitMix64), seeded from the issue date. Both apps implement the same algorithm, and a test case checks its first numbers.
- **Sorting:** every sort has a full tie-break: score high to low, then published time new to old, then story ID.
- **Numbers:** `Double` everywhere, with rounding only where the spec says.
- **Text:** normalised the same way before comparing (Unicode NFC, then lowercase without the device locale). Near-duplicate checks use one stated hash function (MurmurHash3, 32-bit, with fixed seeds), and test cases check the hashes.
- **Tokenizers:** tokenizing the same way on both platforms is the easiest thing to get wrong when running a model. Preferred: build the tokenizer into the ONNX model with onnxruntime-extensions, so both apps run the same graph. Check that it works on both platforms in the milestone 4 benchmark. If it doesn't, each app ships its own tokenizer, and a test case of tokenized text checks the two match.

### Privacy and security

- **No analytics, crash or ad SDKs.** There are no store crash reports either, since the apps aren't in the stores. Settings has a "Copy diagnostics" button: version, device, recent errors and no personal data. Users paste it into a GitHub issue.
- **Network allowlist test:** the app may call only the user's services, article sites, Open-Meteo, the model host and GitHub's release API (the update check). A test fails on any other host found in code or config.
- **Credentials:** stored only in the Keychain or Keystore. A lint rule fails any write to UserDefaults, SharedPreferences or the database of a key named like a token, password or secret.
- **Secret scanning:** GitHub secret scanning and push protection are on. Signing keys and API keys live only in CI secrets.

### Dependencies and licences

- **Few dependencies, each on a list.** Every dependency is listed in `docs/dependencies.md` with what it's for. A PR that adds one must update that file.
- **The app's own licence is MIT**, the same as morning-brief. The repo is public.
- **Licence check:** dependencies and models may use only permissive licences: MIT, Apache-2.0, BSD, ISC, Zlib, and MPL-2.0 for libraries. CI reads every dependency's licence, including indirect ones, from the lock files (`Package.resolved`, Gradle's dependency list, the Python requirements), plus the licence in every model's description file. It fails on GPL, AGPL, LGPL, a missing licence or one it can't recognise.
- **Exceptions** go in `spec/licence-exceptions.yaml`, one entry per library with a written reason. For example, a library offered under two licences where we take the permissive one.
- **Copying code:** code may be copied only from permissively licensed projects, with their copyright notice kept. GPL projects (Read You, Readrops, Capy Reader, Folo) can be read for ideas, not copied from.
- **Credits:** About & privacy lists every dependency and model with its licence, generated from the same check.
- **Updates:** Renovate or Dependabot opens grouped updates weekly. Both apps move to the same ONNX Runtime version in the same week.

### Budgets

CI measures these and fails if a PR goes over:

| Budget | Limit (to be set after the first build) |
|---|---|
| Issue build, Rules mode, 600 articles | measured on a reference device; 20% regression fails |
| App download size, without models | about +5% per PR before review |
| Memory while running the model | set per model in its description file |

### Lint and format

- **Apple:** swift-format.
- **Android:** ktlint and Android Lint.
- **Python:** ruff and pyright.

All of these run in a pre-commit hook and in CI. Warnings fail CI.

## Testing

| Layer | What | Where it runs |
|---|---|---|
| Logic unit tests | `core` functions | every PR, seconds |
| Shared test cases | `spec/fixtures` through each app's runner | every PR that touches the app or `spec/` |
| Service clients | each client against the Docker test servers | every PR that touches `data` |
| Model checks | each model's ONNX output against the Python reference, cosine at least 0.999 | nightly, and on any model or runtime change |
| UI snapshots | key screens: light and dark, largest Dynamic Type or font scale | every PR that touches `ui` |
| UI smoke test | setup, then build an issue, read, save, export a PDF | nightly on a simulator and an emulator, and before each release |
| Differential | random inputs through both apps' logic | nightly |

Service clients and Docker: GitHub's macOS runners don't offer Docker. So:
- the Swift `data` module is kept buildable on Linux and tested there against the Docker servers;
- the Kotlin clients are tested on Linux as well;
- if a client ever needs Apple-only APIs, its tests run against hosted test instances instead, with their address and credentials in CI secrets.

## CI (GitHub Actions)

Which jobs run depends on which paths changed. Any change under `spec/` runs both apps' jobs, because that is how a shared change reaches both apps.

| Job | Runs when these change | Runner | Steps |
|---|---|---|---|
| spec | `spec/`, `tools/` | Linux | check JSON against schemas, regenerate code and diff, check the feature registry, run Python tests |
| servers | `tools/servers/` and the code that fills it | Linux | start and fill the Docker test servers, read them back through their APIs |
| apple-core | `apple/BriefCore`, `spec/` | macOS | `swift test` (logic and shared test cases) |
| apple-app | `apple/`, `spec/` | macOS with Xcode 27 | build iOS and macOS; later also lint, unit and snapshot tests |
| apple-data | `apple/` data module, `spec/` | Linux | build on Linux, client tests against the Docker servers |
| android-core | `android/core`, `spec/` | Linux | JVM tests (logic and shared test cases) |
| android-app | `android/`, `spec/` | Linux | lint, unit and snapshot tests, build the app bundle, client tests against Docker |
| parity | every PR | Linux | posts the feature status table and any new gaps to the PR summary |
| nightly | schedule | both | differential tests, model checks, UI smoke tests, licence and dependency audit |

The repo is public, so GitHub's standard runners, including macOS, are free. The Apple jobs stay path-filtered anyway, to keep PR checks fast.

**One required check.** All jobs live in one workflow, `.github/workflows/ci.yml`. A `changes` job decides which areas a PR touches, and a final `ci-ok` job passes only if every other job passed or was skipped. Branch protection requires `ci-ok` alone. A workflow that is skipped by a path filter never reports a status, which would leave a required check waiting forever; this design avoids that.

**Merging:** `main` is protected by the ruleset in `.github/rulesets/main.json`:
- changes reach `main` only through a pull request; no direct pushes, force pushes or deletion;
- review is requested from the code owners (`.github/CODEOWNERS` lists both maintainers), but an approval is not required to merge;
- all review threads resolved;
- `ci-ok` green on a branch that is up to date with `main`;
- squash merge only, so history stays linear;
- no bypass, for anyone, including admins.

The ruleset is stored in the repo so it's reviewed like code. Apply or update it with:

```sh
gh api repos/{owner}/{repo}/rulesets --method POST --input .github/rulesets/main.json
# later changes: PUT repos/{owner}/{repo}/rulesets/<id> with the same file
```

**Repo settings** that live on GitHub, not in a file:
- squash is the only merge method (the title comes from the PR, the message from its commits), and branches are deleted after merging;
- secret scanning and push protection are on;
- maintainers keep "Keep my email addresses private" on in their GitHub account, because a merge on the website is stamped with the account's email.

## Releases (CD)

The apps aren't in any app store. Every release is a set of files on a GitHub Release in this repo, built and signed by CI.

**One version for all platforms.**
- Android, macOS and the iPhone and iPad app share one version number, for example 1.4.0, and the release notes are generated from the same commits.
- Build numbers come from the CI run number.
- A tag `v1.4.0` starts the release workflow, but only after the release gate passes: no parity gaps, and every flag that is on is done on every platform it lists.

**App ID:** `io.github.theurgicduke771.morningbrief` on every platform. It can't change after the first release without breaking updates.

### What each release contains

| File | Signed with | How users install it |
|---|---|---|
| `MorningBrief-1.4.0.apk` | our Android release key, the same key for every release | open the file; updates install over the old version because the key matches |
| `MorningBrief-1.4.0.dmg` | the app inside is signed with our self-signed Mac code-signing certificate, the same one for every release | open the disk image, drag the app to Applications, then open it once with System Settings › Privacy & Security › Open Anyway |
| `MorningBrief-1.4.0.ipa` | unsigned | SideStore or AltStore signs it with the user's own Apple ID |
| `SHA256SUMS` | — | checksums of every file above |
| `SHA256SUMS.minisig` | our minisign key | lets anyone check the checksum file itself |

Every file also gets a GitHub build attestation, so anyone can confirm it was built by this repo's CI from a given commit: `gh attestation verify MorningBrief-1.4.0.apk -R <owner>/<repo>`.

### Why each piece

- **A disk image for the Mac, not a zip or a bare `.app`:** an `.app` is a folder, so it can't be a release file on its own; it has to be packed into a `.zip` or a `.dmg`. A disk image with an Applications shortcut steers people into moving the app before they open it. An app opened straight from Downloads after a download is run by macOS from a hidden, read-only copy (App Translocation). Updates and saved settings get confusing that way. A `.zip` is only added later if an auto-updater or a Homebrew tap needs one.

- **The same Android key every time** is what makes updates work: Android installs an update only if it's signed with the same key as the installed app. The key's SHA-256 fingerprint is published in the README, so users, and tools such as Obtainium and AppVerifier, can check it.
- **The same Mac certificate every time:** macOS still shows "Open Anyway" once, because it doesn't trust a self-signed certificate. But a stable signing identity lets later versions keep access to the Keychain items saved by earlier ones. Unsigned (ad-hoc) builds change identity on every release, which would ask users for Keychain access again after every update. Confirm this early on a real Mac.
- **No signature on the `.ipa`:** a sideloaded app must be signed by the person installing it. We can't sign for them without a paid Apple account.
- **The checksum file and its signature:** a checksum alone only catches a broken download. If someone could replace the files on the release page, they could replace the checksum file too. The minisign signature and the build attestation cover that case.

### Keys

| Key | Where it lives | If it's lost or leaked |
|---|---|---|
| Android release keystore | GitHub Actions secret, plus two offline backups (for example an encrypted USB drive and a password manager) | **Lost:** no further updates are possible; users would have to uninstall, which loses their data unless they export it first. **Leaked:** rotate to a new key with APK Signature Scheme v3 key rotation, so installed copies accept the new key. |
| Mac self-signed certificate | GitHub Actions secret, plus offline backups | Make a new one. Users click "Open Anyway" once more and allow Keychain access again. |
| minisign key | GitHub Actions secret, plus offline backups | Publish the new public key in the README and say why in the release notes. |

Release builds are signed only in CI, never on a laptop. The signing workflow runs only for pushes to `main` and for release tags, never for pull requests, so code from a PR can't reach the keys.

### Updates

- **Android:** the app checks GitHub Releases at most once a day and shows "Version 1.4.0 is available" with a link to the APK. Users of Obtainium can track the repo instead. The check can be turned off.
- **macOS:** the same check and banner. The user drags the new version from the disk image over the old one in Applications.
- **iPhone and iPad:** a SideStore and AltStore source file (`apps.json`) is published with each release, so sideloaders get the update in SideStore.

### Release steps

| Stage | What happens |
|---|---|
| Every merge to `main` | CI builds all three artifacts as a pre-release named `nightly`. The nightly Android and Mac builds use a separate app ID (`….nightly`), so they install next to the release version instead of replacing it. |
| Release candidate | tag `v1.4.0-rc.1`: a GitHub pre-release |
| Release | tag `v1.4.0`: a GitHub Release with the files, `SHA256SUMS`, its signature and the attestations |
| Rollback | mark the release as a pre-release again and point the update check at the previous one; ship a fix |

- **Tooling:** plain GitHub Actions: Gradle and `apksigner` for Android, `xcodebuild` and `codesign` for macOS and the `.ipa`, `hdiutil` for the disk image, `minisign`, and `actions/attest-build-provenance` for the attestations.
- **Checklist:** each release is checked against `docs/release-checklist.md`, including installing the update over the previous version on a real phone and a real Mac.
- **Android developer verification:** Google's rollout reaches every country from January 2027. Register the package name and signing key with Google before it reaches our users, so installs don't need the "advanced flow". Registration doesn't mean publishing on Google Play.

### Models

- Models are hosted on GitHub Releases for v1: the same place, checksums and attestations as the apps, and files up to 2 GB fit every model on the lists. Revisit if the list grows.
- Models are released separately from the app, under their own tags (`models-2027.01`) in this repo.
- `tools/` publishes each model with its description file and checksum, and updates a model list that the app downloads.
- Each description file has a format version, and the app ignores models whose format it doesn't understand.
- A bad model is rolled back by editing that list. No app release is needed.

## Branches, commits and reviews

- **Branches:** trunk-based. Short-lived branches off `main`, merged within days.
- **Size:** one purpose per PR (a feature, fix or tooling change), aiming for under about 400 changed lines, not counting generated files and test case JSON. Every commit builds and passes its area's tests by itself.
- **Commit messages** follow Conventional Commits and name a scope: `feat(apple):`, `fix(android):`, `feat(spec):`, `chore(tools):`. The release notes are built from these.
- **Splitting work:** a feature that needs both apps is three PRs (spec, Apple, Android), all naming the feature ID. Small fixes that touch both apps can be one PR.
- **The PR template** asks:
  - which feature ID this is;
  - whether `spec/` changed;
  - whether the other platform needs the same change, and if so its issue link;
  - whether screenshots for UI changes are attached.
- **Review:** the other maintainer is asked to review every PR, but approval is optional (see "Merging"). Wait for their review on anything that changes behaviour, `spec/` or CI. An automated code review on each PR is a useful extra pair of eyes.
- **Decision records:** each significant decision gets a short record in `docs/adr/`. Start with the decisions already in PLAN.md: two native apps, ONNX Runtime, no server, curated models only.

## Working with Claude in this repo

`AGENTS.md` at the root, plus one in `apple/`, `android/`, `spec/` and `tools/`, states the working rules. Each folder's `CLAUDE.md` imports its `AGENTS.md`, so Claude Code and other agents read the same rules:

- **Spec first:** change `spec/` and the test cases before changing behaviour in either app.
- **Either app:** after a behaviour change in one app, open or update the matching issue for the other, or port the change in the same session and run its test cases.
- **Generated files:** never edit them by hand; run the generator.
- **Core:** keep it pure, and follow the determinism rules above.
- **Before calling a change done:** run that app's `core` tests and its shared test cases.

Porting goes well with this setup. Once a feature passes its test cases on one platform, porting it to the other with the same names, then running the same test cases, is a well-defined task.
