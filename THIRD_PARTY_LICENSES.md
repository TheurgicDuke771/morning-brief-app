# Third-party licences and acknowledgements

Morning Brief is MIT licensed (see [LICENSE](LICENSE)). This file lists third-party work that is in this repository, shipped in the apps or used to build them, and credits work the project builds on.

Once the licence check exists (see [docs/ENGINEERING.md](docs/ENGINEERING.md), "Dependencies and licences"), the "Shipped in the apps" table will be generated from it, and the apps' About & privacy screen will show the same list. Until then this file is kept up to date by hand: a PR that adds, removes or upgrades a dependency updates it.

## Shipped in the apps

Nothing third-party is shipped yet. Expected entries, as they are added:

| Component | Used for | Licence |
|---|---|---|
| ONNX Runtime | running the embedding models | MIT |
| Fonts: UnifrakturCook, Playfair Display, Source Serif 4, Libre Franklin | masthead, headlines, body text, interface | SIL Open Font License 1.1 |
| Models: bge-small-en-v1.5, EmbeddingGemma 2, and the models on the "Pick your own model" list | Smart picker | MIT or Apache-2.0, per model |

Models are downloaded by the app, not stored in this repository. Each model's licence and source are in its description file.

## Included in this repository

| File | Component | Licence | Copyright |
|---|---|---|---|
| `android/gradlew`, `android/gradlew.bat`, `android/gradle/wrapper/gradle-wrapper.jar` | Gradle Wrapper | Apache-2.0 | © 2015 the original authors |
| `tools/reference/morning-brief/` | morning-brief, unmodified copy at commit `e6dc550` (development only, not shipped) | MIT | © 2026 The Morning Brief contributors |

## Used only for development and tests (not shipped)

| Component | Where | Licence |
|---|---|---|
| Kotlin and the Kotlin Gradle plugin | `android/` build | Apache-2.0 |
| kotlinx-serialization-json | `android/core` tests | Apache-2.0 |
| JUnit | `android/core` tests | EPL-2.0 |
| Gradle | `android/` build | Apache-2.0 |
| typer, ruamel.yaml | `tools/` | MIT |
| ruff, pyright, pytest | `tools/` lint, types, tests | MIT |
| hypothesis | `tools/` tests | MPL-2.0 |

Their own dependencies are pinned in `tools/uv.lock` and `android/gradle/libs.versions.toml`. They use MIT, BSD, ISC, Apache-2.0 and PSF-2.0 licences.

## Acknowledgements

- **[morning-brief](https://github.com/TheurgicDuke771/morning-brief)** (MIT, © 2026 The Morning Brief contributors): the original Python project. This app ports its story-picking rules, and its output is used to build the shared test cases.
- **SplitMix64**: Guy L. Steele Jr., Doug Lea and Christine H. Flood, "Fast Splittable Pseudorandom Number Generators", OOPSLA 2014. The constants follow Sebastiano Vigna's public-domain reference implementation.
