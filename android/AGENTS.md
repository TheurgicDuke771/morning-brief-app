# android: instructions for agents

- **Kotlin 2.5, JVM toolchain 25, output limited to Java 17.** Jetpack Compose for UI (in `:app`, once it exists).
- **`:core`, `:data` and `:ml` are Kotlin/JVM modules:** no `android.*` imports. Android-only code lives in `:platform`, `:app` and the Android part of `:store`.
- **`:core` is pure:** no network, files, `System.currentTimeMillis()`, `Locale.getDefault()` or `Random()`. Time, time zone, locale and random seeds are parameters.
- **Same names as the Apple app** for types and functions (see `docs/glossary.md`).
- **Test cases** in `spec/fixtures/` are read straight from the repo (the `fixtures.dir` system property set in `core/build.gradle.kts`); don't copy them.
- **Versions** live in `gradle/libs.versions.toml` only.
- **Run before saying you're done:** `cd android && ./gradlew :core:test`.
