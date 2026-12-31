# Reference copy of morning-brief

`morning-brief/` is an unmodified copy of the original Python project, used to build the shared test cases for the Rules picker (`mb fixtures daily`, milestone 1). It is never shipped and never imported by `mbtools` directly at build time.

| | |
|---|---|
| Source | https://github.com/TheurgicDuke771/morning-brief |
| Commit | `e6dc5503b0cfcb09234dfc70691cbe89710b041a` (2026-12-30) |
| Licence | MIT, © 2026 The Morning Brief contributors (`morning-brief/LICENSE`) |
| Files | `daily.py`, `settings.py`, `paper.py`, `readeck_read.py`, `requirements.txt`, `LICENSE` |

Rules:
- **Don't edit these files.** Lint, format and the file-hygiene hooks skip this folder.
- **To update:** copy the files from a newer upstream commit, update the commit above, and regenerate the test cases in the same PR, so any change in the expected picks is visible in review.
