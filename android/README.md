# Android app

Kotlin and Jetpack Compose.

| Module | What | Kind | Status |
|---|---|---|---|
| `:core` | pure logic: dedup, ranking, learning, issue rules | Kotlin/JVM | started |
| `:data`, `:ml` | data and model modules | Kotlin/JVM | milestones 2 and 4 |
| `:store` | Room and settings | Kotlin Multiplatform (Android, desktop) | milestone 2 (needs the Android SDK) |
| `:platform` | Keystore, WorkManager, MediaStore | Android library | milestone 2 |
| `:app` | Compose UI | Android app | milestone 3 (needs the Android SDK) |

`:core`, `:data` and `:ml` are plain JVM modules so the v2 desktop app can reuse them.

```sh
./gradlew :core:test
```

Needs JDK 25. The compiled code targets Java 17, and the compiler rejects newer Java library calls.
