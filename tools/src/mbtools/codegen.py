"""Generates Swift and Kotlin source from spec/constants.yaml and spec/flags.yaml.

Names are the same in both languages: `issue.reading_minutes` becomes
`SpecConstants.Issue.readingMinutes`. UI copy is not generated yet: its files belong to
the app projects, which don't exist yet.
"""

import json
import re
from pathlib import Path
from typing import Any, Literal, cast

from mbtools import REPO, SPEC
from mbtools.spec import load

Lang = Literal["swift", "kotlin"]

SWIFT_DIR = Path("apple/BriefCore/Sources/BriefCore/Generated")
KOTLIN_DIR = Path("android/core/src/main/kotlin/app/morningbrief/core/generated")

KEY = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")
INT32_MAX = 2**31 - 1
TYPES: dict[Lang, dict[type, str]] = {
    "swift": {bool: "Bool", int: "Int", float: "Double", str: "String"},
    "kotlin": {bool: "Boolean", int: "Int", float: "Double", str: "String"},
}


def camel(key: str) -> str:
    if not KEY.fullmatch(key):
        raise ValueError(f"'{key}' must be lower_snake_case")
    first, *rest = key.split("_")
    return first + "".join(part.capitalize() for part in rest)


def pascal(key: str) -> str:
    name = camel(key)
    return name[0].upper() + name[1:]


def literal(value: Any, lang: Lang) -> str:
    if value is None:
        return "nil" if lang == "swift" else "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        if abs(value) > INT32_MAX:
            raise ValueError(f"{value} doesn't fit Kotlin's Int")
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, str):
        if not value.isprintable():
            raise ValueError(f"{value!r} has control characters")
        text = json.dumps(value, ensure_ascii=False)
        return text.replace("$", "\\$") if lang == "kotlin" else text
    raise ValueError(f"unsupported value {value!r}")


def type_and_literal(value: Any, lang: Lang) -> tuple[str, str]:
    if not isinstance(value, list):
        if type(value) not in TYPES[lang]:
            raise ValueError(f"unsupported value {value!r}")
        return TYPES[lang][type(value)], literal(value, lang)
    items = cast(list[Any], value)
    kinds: set[type[Any]] = {cast(type[Any], type(v)) for v in items if v is not None}
    if len(kinds) != 1 or not kinds <= set(TYPES[lang]):
        raise ValueError(f"list items must share one simple type: {items!r}")
    item = TYPES[lang][kinds.pop()] + ("?" if None in items else "")
    body = ", ".join(literal(v, lang) for v in items)
    return (f"[{item}]", f"[{body}]") if lang == "swift" else (f"List<{item}>", f"listOf({body})")


def members(values: dict[str, Any], lang: Lang, depth: int = 1) -> list[str]:
    pad = "    " * depth
    let, group = (
        ("public static let", "public enum") if lang == "swift" else ("public val", "public object")
    )
    lines: list[str] = []
    after_group = False
    seen: set[str] = set()
    for key, value in values.items():
        nested = isinstance(value, dict)
        name = pascal(key) if nested else camel(key)
        if name in seen:
            raise ValueError(f"two keys become '{name}'")
        seen.add(name)
        try:
            if nested:
                inner = members(cast(dict[str, Any], value), lang, depth + 1)
                lines += ["", f"{pad}{group} {name} {{", *inner, f"{pad}}}"]
            else:
                kind, text = type_and_literal(value, lang)
                gap = [""] if after_group else []
                lines += [*gap, f"{pad}{let} {name}: {kind} = {text}"]
        except ValueError as e:
            raise ValueError(f"{key}: {e}") from e
        after_group = nested
    return lines[1:] if lines and not lines[0] else lines


def render(name: str, source: str, values: dict[str, Any], lang: Lang) -> str:
    head = [f"// Generated from spec/{source} by `mb codegen`. Do not edit.", ""]
    if lang == "kotlin":
        head += ["package app.morningbrief.core.generated", ""]
    body = members(values, lang)
    opening = f"public {'enum' if lang == 'swift' else 'object'} {name}"
    block = [f"{opening} {{", *body, "}"] if body or lang == "swift" else [opening]
    return "\n".join([*head, *block]) + "\n"


def outputs(spec: Path = SPEC) -> dict[Path, str]:
    """Every generated file, as a path relative to the repo, and its content."""
    constants = cast(dict[str, Any], load(spec / "constants.yaml"))
    flags = cast(list[dict[str, Any]], load(spec / "flags.yaml") or [])
    names = [str(f["name"]) for f in flags]
    if len(names) != len(set(names)):
        raise ValueError("flags.yaml: duplicate flag name")
    for flag in flags:
        if not isinstance(flag["default"], bool):
            raise ValueError(f"flags.yaml: {flag['name']}: default must be true or false")
    sources: list[tuple[str, str, dict[str, Any]]] = [
        ("SpecConstants", "constants.yaml", constants),
        ("Flags", "flags.yaml", {str(f["name"]): f["default"] for f in flags}),
    ]
    files: dict[Path, str] = {}
    for name, source, values in sources:
        files[SWIFT_DIR / f"{name}.swift"] = render(name, source, values, "swift")
        files[KOTLIN_DIR / f"{name}.kt"] = render(name, source, values, "kotlin")
    return files


def stale(repo: Path = REPO, spec: Path = SPEC) -> list[Path]:
    """Generated files that are missing, out of date, or no longer generated."""
    want = outputs(spec)
    wrong = {
        p for p, text in want.items() if not (repo / p).exists() or (repo / p).read_text() != text
    }
    found = {f.relative_to(repo) for d in (SWIFT_DIR, KOTLIN_DIR) for f in (repo / d).glob("*.*")}
    return sorted(wrong | (found - set(want)))


def write(repo: Path = REPO, spec: Path = SPEC) -> list[Path]:
    """Brings the generated files up to date and returns the ones that changed."""
    want = outputs(spec)
    changed = stale(repo, spec)
    for path in changed:
        if path in want:
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(want[path])
        else:
            (repo / path).unlink()
    return changed
