import json
from pathlib import Path
from typing import Any

import pytest

from mbtools import codegen


def make_spec(root: Path, constants: str, flags: str = "[]\n") -> Path:
    spec = root / "spec"
    spec.mkdir(exist_ok=True)
    (spec / "constants.yaml").write_text(constants)
    (spec / "flags.yaml").write_text(flags)
    (spec / "strings").mkdir(exist_ok=True)
    (spec / "strings" / "en.yaml").write_text("app.name:\n  en: Morning Brief\n")
    return spec


def test_repo_generated_files_are_up_to_date() -> None:
    assert codegen.stale() == []


def test_same_names_and_values_in_both_languages(tmp_path: Path) -> None:
    spec = make_spec(
        tmp_path,
        "issue:\n  reading_minutes: 20\n  ratio: 0.5\nretention:\n  options_days: [7, null]\n",
        "- {name: social_sources, feature: F-020, default: false}\n",
    )
    files = {p.name: text for p, text in codegen.outputs(spec).items()}
    assert (
        "    public enum Issue {\n        public static let readingMinutes: Int = 20\n"
        in (files["SpecConstants.swift"])
    )
    assert (
        "    public object Issue {\n        public val readingMinutes: Int = 20\n"
        in (files["SpecConstants.kt"])
    )
    assert "ratio: Double = 0.5" in files["SpecConstants.kt"]
    assert "optionsDays: [Int?] = [7, nil]" in files["SpecConstants.swift"]
    assert "optionsDays: List<Int?> = listOf(7, null)" in files["SpecConstants.kt"]
    assert "public static let socialSources: Bool = false" in files["Flags.swift"]
    assert "public val socialSources: Boolean = false" in files["Flags.kt"]


def test_strings_are_escaped() -> None:
    assert codegen.literal('a "b" \\ $c', "swift") == r'"a \"b\" \\ $c"'
    assert codegen.literal('a "b" \\ $c', "kotlin") == r'"a \"b\" \\ \$c"'


@pytest.mark.parametrize(
    "values",
    [
        {"Bad-Key": 1},
        {"mixed": [1, "a"]},
        {"empty": []},
        {"nothing": None},
        {"big": 2**31},
        {"a_1": 1, "a1": 2},
    ],
)
def test_unsupported_input_is_an_error(values: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match=r"\w"):
        codegen.members(values, "kotlin")


def test_write_then_check_finds_edits_and_leftovers(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, "topics: [world]\n")
    assert len(codegen.write(tmp_path, spec)) == 5
    assert codegen.stale(tmp_path, spec) == []

    edited = codegen.SWIFT_DIR / "Flags.swift"
    leftover = codegen.KOTLIN_DIR / "Old.kt"
    (tmp_path / edited).write_text("changed by hand")
    (tmp_path / leftover).write_text("")
    assert set(codegen.stale(tmp_path, spec)) == {edited, leftover}

    codegen.write(tmp_path, spec)
    assert codegen.stale(tmp_path, spec) == []
    assert not (tmp_path / leftover).exists()


def test_string_catalog_uses_the_apple_text_where_there_is_one() -> None:
    catalog = codegen.string_catalog(
        {"b.title": {"en": "Título", "apple": "Mac “B”"}, "a.title": {"en": "A", "android": "X"}}
    )
    strings = json.loads(catalog)["strings"]
    values = {k: v["localizations"]["en"]["stringUnit"]["value"] for k, v in strings.items()}
    assert list(values.items()) == [("a.title", "A"), ("b.title", "Mac “B”")]


@pytest.mark.parametrize(
    "strings",
    [
        {"Bad.Key": {"en": "a"}},
        {"a.b": {"en": "a"}, "a_b": {"en": "b"}},
        {"a": {"apple": "a"}},
        {"a": {"en": "a", "mac": "b"}},
        {"a": {"en": " "}},
        {"a": {"en": "%d stories"}},
    ],
)
def test_unsupported_strings_are_an_error(strings: dict[str, dict[str, str]]) -> None:
    with pytest.raises(ValueError, match=r"\w"):
        codegen.texts(strings, "apple")
