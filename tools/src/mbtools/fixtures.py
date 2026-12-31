"""Writes generated test cases into spec/fixtures."""

import json
from pathlib import Path
from typing import Any

from mbtools import FIXTURES, ads, rules_cases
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


def outputs() -> dict[Path, str]:
    """Every generated test case file, as a path inside spec/fixtures, and its content."""
    files = {Path("rng/splitmix64.json"): render(rng_cases())}
    files[Path("ads") / "titles.json"] = render(ads.cases())
    for name in rules_cases.FILES:
        files[Path("rules") / name] = render(rules_cases.build(name))
    return files


def stale(root: Path = FIXTURES) -> list[Path]:
    """Generated files that are missing or no longer match the generator."""
    return [
        root / path
        for path, text in outputs().items()
        if not (root / path).exists() or (root / path).read_text() != text
    ]


def write(root: Path = FIXTURES) -> list[Path]:
    """Brings the generated files up to date and returns the ones that changed."""
    want = outputs()
    changed = stale(root)
    for path in changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(want[path.relative_to(root)])
    return changed
