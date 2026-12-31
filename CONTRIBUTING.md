# Contributing

Thanks for helping. This project is two native apps, Swift for iPhone and Mac and Kotlin for Android, that must behave the same. Most of the rules below exist to keep them in step. The full reasoning is in [docs/ENGINEERING.md](docs/ENGINEERING.md).

## Before you start

- **Bugs:** open an issue with the bug template. Paste the output of Settings › Copy diagnostics if you can.
- **Features:** open an issue with the feature template first, so it gets an ID (`F-0xx`) and a place in [`spec/features.yaml`](spec/features.yaml).
- **Small fixes** (typos, docs, an obvious bug in one app) can go straight to a pull request.

## Setting up

| Area | Needs | First run |
|---|---|---|
| Git hooks | [uv](https://docs.astral.sh/uv/) | `uv tool install pre-commit && pre-commit install` |
| `tools/` | [uv](https://docs.astral.sh/uv/) | `cd tools && uv sync` |
| `apple/` | Xcode 27 (the BriefCore package also builds with the Swift command-line tools) | `cd apple/BriefCore && swift test` |
| `android/` | JDK 25; Android Studio for the app module | `cd android && ./gradlew :core:test` |
| Test servers | Docker | `cd tools && uv run mb servers up` (see `tools/servers/README.md`) |

## How a change flows

1. **Spec first.** If behaviour changes, change `spec/` first: the test cases in `spec/fixtures/`, constants, flags, data model or copy. Then run `uv run mb codegen` in `tools/` to regenerate the files both apps use.
2. **Then each app.** Implement the change in `apple/` and `android/`, in the same PR or in follow-up PRs that name the same feature ID. Set your platform's status in `spec/features.yaml` to `done` only when its test cases pass.
3. **Both apps keep the same names** for modules, types and functions. See [docs/glossary.md](docs/glossary.md).

Generated files (anything with a "generated, do not edit" header) are never edited by hand.

## Rules the code must follow

- **`core` is pure logic:** no UI, network, disk, clock, locale or randomness. Those are passed in. See "Determinism rules" in the engineering guide.
- **No analytics, crash-reporting or ad SDKs**, and no network calls outside the allowlist in the engineering guide.
- **Credentials** live only in the Keychain or the Android Keystore.
- **Dependencies:** permissive licences only (MIT, Apache-2.0, BSD, ISC, Zlib, MPL-2.0). CI blocks GPL, AGPL, LGPL and unknown licences. Add every new dependency to [docs/dependencies.md](docs/dependencies.md) with what it's for.
- **Copying code:** only from permissively licensed projects, keeping their copyright notice. GPL projects can be read for ideas, not copied from.

## Commits and pull requests

**Keep changes small, testable and reproducible.**
- **One purpose per PR:** a single feature, fix or piece of tooling. A feature that needs both apps is split into a spec PR, an Apple PR and an Android PR, each green on its own.
- **One logical change per commit.** Every commit builds and passes its area's tests by itself, so `git bisect` works.
- **Short:** aim for under about 400 changed lines, not counting generated files and test case JSON. If a PR grows past that, split it.
- **Testable:** the PR says how to check it, and adds or updates the tests or test cases that prove it.
- **Reproducible:**
  - Versions are pinned and lock files committed: `tools/uv.lock`, the Gradle wrapper and `libs.versions.toml`, and `Package.resolved` once the Apple side has dependencies.
  - Tests don't depend on the network (except the Docker test servers), the current time or a random seed that isn't fixed.

**Branches and messages:**
- Branch from `main`, keep branches short-lived, squash merge.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/) with a scope: `feat(apple):`, `fix(android):`, `feat(spec):`, `chore(tools):`, `docs:`.
- Fill in the PR template: feature ID, whether `spec/` changed, and whether the other app needs the same change.
- A PR merges when the `ci-ok` check is green and its review threads are resolved. Review is requested from the maintainers; approval is encouraged but not required. `main` accepts no direct pushes.

## AI-assisted contributions

These are welcome. The same rules apply, and the person opening the PR is responsible for every line. Agent instructions are in [AGENTS.md](AGENTS.md).

## Licence

By contributing, you agree that your contributions are licensed under the [MIT licence](LICENSE).
