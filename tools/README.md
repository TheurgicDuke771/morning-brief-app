# tools

Python, development only. Nothing here ships in the apps.

```sh
uv sync                 # once
uv run mb --help
uv run mb check         # everything CI runs for tools/ and spec/
uv run mb spec check    # validate spec/
uv run mb fixtures      # regenerate generated test cases, including the original daily.py's picks
uv run mb servers up    # start the Docker test servers; also `check` and `down`
uv run mb codegen       # generate Swift and Kotlin files from spec/
```

Planned commands, by milestone (see docs/ENGINEERING.md, "What tools/ covers" in docs/PLAN.md):

| Command | Job | Milestone |
|---|---|---|
| `mb codegen` for strings | UI copy into the apps' string files; constants and flags are done | 1 |
| `mb servers` for read-later | Readeck, Wallabag and Karakeep; the feed servers are done | 1 |
| `mb compare` | compare an app's output with a test case | 1 |
| `mb difftest` | random inputs through both apps' logic | 2 |
| `mb models export/verify/publish` | ONNX export, shrinking, checks, upload | 4 |
| `mb calibrate` | "same story" cut-offs per model | 4 |
| `mb topics` | topic vectors per model | 4 |
| `mb replay` | offline replay for tuning weights | 4 |
