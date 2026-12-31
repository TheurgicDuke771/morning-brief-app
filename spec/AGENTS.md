# spec: instructions for agents

- This folder is the source of truth. Change it before changing behaviour in either app.
- Every feature in `features.yaml` has an ID (`F-0xx`; platform-only features use `F-1xx`), its test cases and a status per platform: `planned`, `in-progress` or `done`.
- A platform's status becomes `done` only when that app passes every test case for the feature.
- Test cases are JSON. Numbers that don't fit in a double (64-bit integers, hashes) are written as decimal strings.
- After changing `constants.yaml`, `flags.yaml`, `schema/` or `strings/`, run `uv run mb codegen` in `tools/`, and commit the generated files with the change.
- Check your change with `cd tools && uv run mb spec check`.
