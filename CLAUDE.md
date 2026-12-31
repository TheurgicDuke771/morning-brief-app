@AGENTS.md

## Claude-specific notes

- Each area has its own `CLAUDE.md`, which imports that area's `AGENTS.md`. Claude Code loads them when you work in that folder.
- For a feature that touches both apps, finish and test one app, then port it to the other in the same session, using the same names, and run the same test cases.
- Throwaway scripts stay out of the repo. Anything worth keeping goes in `tools/` as an `mb` subcommand.
