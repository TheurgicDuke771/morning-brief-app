"""Writes generated test cases into spec/fixtures."""

import json
from pathlib import Path
from typing import Any

from mbtools import FIXTURES
from mbtools.rng import take

RNG_SEEDS = [("zero", 0), ("issue-date", 20261231), ("arbitrary", 1234567), ("max", (1 << 64) - 1)]


def rng_cases(count: int = 5) -> list[dict[str, Any]]:
    return [
        {
            "name": name,
            "input": {"seed": str(seed), "count": count},
            "expected": {"values": [str(v) for v in take(seed, count)]},
        }
        for name, seed in RNG_SEEDS
    ]


def render(cases: list[dict[str, Any]]) -> str:
    return json.dumps(cases, indent=2) + "\n"


def write_rng(root: Path = FIXTURES) -> Path:
    path = root / "rng" / "splitmix64.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(rng_cases()))
    return path


def stale(root: Path = FIXTURES) -> list[Path]:
    """Generated fixture files whose content no longer matches the generator."""
    path = root / "rng" / "splitmix64.json"
    if not path.exists() or path.read_text() != render(rng_cases()):
        return [path]
    return []
