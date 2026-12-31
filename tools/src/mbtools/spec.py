"""Validates the files in spec/."""

from pathlib import Path
from typing import Any, cast

from ruamel.yaml import YAML

from mbtools import FIXTURES, SPEC

PLATFORMS = {"apple", "android"}
STATUSES = {"planned", "in-progress", "done"}


def load(path: Path) -> Any:
    yaml: Any = YAML(typ="safe")
    return yaml.load(path.read_text())


def check_features(spec: Path = SPEC) -> list[str]:
    errors: list[str] = []
    raw = load(spec / "features.yaml")
    if not isinstance(raw, list):
        return ["features.yaml: expected a list"]
    seen: set[str] = set()
    for item in cast(list[dict[str, Any]], raw):
        fid = str(item.get("id", "?"))
        if fid in seen:
            errors.append(f"{fid}: duplicate id")
        seen.add(fid)
        platforms = set(item.get("platforms") or [])
        status = cast(dict[str, str], item.get("status") or {})
        if not platforms or not platforms <= PLATFORMS:
            errors.append(f"{fid}: platforms must be a non-empty subset of {sorted(PLATFORMS)}")
        if set(status) != platforms:
            errors.append(f"{fid}: status must list exactly the feature's platforms")
        for platform, value in status.items():
            if value not in STATUSES:
                errors.append(f"{fid}: {platform} status '{value}' not in {sorted(STATUSES)}")
        if "done" in status.values():
            patterns = cast(list[str], item.get("fixtures") or [])
            if patterns and not any(any((spec / "fixtures").glob(p)) for p in patterns):
                errors.append(f"{fid}: marked done but has no test case files")
    return errors


def check_yaml_files(spec: Path = SPEC) -> list[str]:
    errors: list[str] = []
    for path in sorted(spec.rglob("*.yaml")):
        try:
            load(path)
        except Exception as e:
            errors.append(f"{path.relative_to(spec)}: {e}")
    return errors


def check(spec: Path = SPEC) -> list[str]:
    from mbtools.fixtures import stale

    errors = check_yaml_files(spec) + check_features(spec)
    errors += [f"{p.relative_to(spec)}: out of date, run `mb fixtures`" for p in stale(FIXTURES)]
    return errors
