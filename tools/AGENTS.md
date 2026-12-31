# tools: instructions for agents

- Python 3.13, managed with uv. Run everything through `uv run` and add libraries with `uv add` (or `uv add --dev` for tooling). Never use `pip install`.
- One package, `mbtools`, with one command line, `mb` (Typer). Each job is a subcommand; no loose scripts.
- Heavy model libraries (torch, transformers, optimum, onnx) go in an optional `models` dependency group when model work starts, so CI's main job stays light.
- Generated test cases come from code in `mbtools`, never from hand edits to their files.
- pyright runs in strict mode; type everything.
- Run before saying you're done: `uv run mb check`.
