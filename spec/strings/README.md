# UI copy

English UI copy. `mb codegen` generates `apple/MorningBrief/Generated/Localizable.xcstrings` from it, and will generate `res/values/strings.xml` once the Android app module exists.

Each key has one English text. A platform override is allowed where the platforms really differ, for example "Open Anyway" exists only on Mac.

```yaml
model_switch.title:
  en: Before you switch model
settings.title:
  en: Settings
  apple: Settings…
```

Overrides are `apple` and `android`. Numbers or names inside a text (`%`) and plurals aren't supported yet; `mb codegen` stops with an error.
