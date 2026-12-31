"""What each case is meant to show, stated by hand, so a case can't quietly stop testing it."""

from typing import Any

import pytest

from mbtools import fixtures, rules_cases

TOP: dict[str, list[str]] = {
    "no-items": [],
    "weight-and-age": ["b", "a", "c"],
    "left-out": ["part-word", "text-31"],
    "text-length-in-code-points": ["accents-32"],
    "feed-name-prefix": ["starts"],
    "same-link-in-two-feeds": ["copy-1", "other"],
    "related-by-rare-words": ["lead", "three"],
    "related-by-running-name": ["n1", "n5"],
    "name-in-three-titles": ["n1", "n2", "n3"],
    "limits-and-order": ["n1", "s1", "t1", "t2", "o1"],
    "stops-at-six": ["c1", "c2", "c3", "c4", "c5", "c6"],
}
BRIEF: dict[str, list[str]] = {
    "newest-two-per-feed": ["g1", "g2", "h1"],
    "name-anywhere": ["inside"],
    "left-out": ["g1", "g2"],
    "stops-at-five": ["g1", "h1", "c1", "g2", "h2"],
}
FULL: dict[str, tuple[list[str], list[str]]] = {
    "saved-first-oldest-first": (["old", "new", "feed"], []),
    "long-saved-article-is-cut": (["exactly", "over"], []),
    "over-budget-waits": (["a", "b", "fits"], ["too-long"]),
    "four-articles": (["s1", "s2", "s3", "s4"], ["s5"]),
    "saved-left-out": (["good"], []),
    "feed-left-out": (["words-1800", "chars-3001"], []),
    "newest-day-then-longest": (["today-long", "today-short"], []),
    "saved-and-in-a-feed": (["s", "different"], []),
}


def expected(file: str) -> dict[str, dict[str, Any]]:
    return {case["name"]: case["expected"] for case in rules_cases.build(file)}


def test_top_stories() -> None:
    cases = expected("top-stories.json")
    picked = {name: [s["id"] for s in case["stories"]] for name, case in cases.items()}
    busy = picked.pop("busy-day")
    assert picked == TOP
    assert len(busy) == 6

    stories = {name: {s["id"]: s for s in case["stories"]} for name, case in cases.items()}
    assert stories["related-by-rare-words"]["lead"]["related"] == ["twin"]
    assert stories["related-by-running-name"]["n1"]["related"] == ["n2", "n3", "n4"]
    # 2.5 for the feed, 1.5 for each of two copies, less an hour's age
    assert stories["same-link-in-two-feeds"]["copy-1"]["score"] == pytest.approx(5.5 - 1 / 24)


def test_tech_brief() -> None:
    cases = expected("tech-brief.json")
    assert {name: case["stories"] for name, case in cases.items()} == BRIEF


def test_full_articles() -> None:
    cases = expected("full-articles.json")
    picked = {n: ([a["id"] for a in c["articles"]], c["waiting"]) for n, c in cases.items()}
    assert picked == FULL
    cut = cases["long-saved-article-is-cut"]["articles"]
    assert [a["opening_only"] for a in cut] == [False, True]


@pytest.mark.parametrize("file", rules_cases.FILES)
def test_input_order_leaves_no_ambiguous_ties(file: str) -> None:
    for case in rules_cases.build(file):
        times = [i["published"] for i in case["input"]["items"]]
        assert times == sorted(times, reverse=True), case["name"]
        assert len(times) == len(set(times)), case["name"]


def test_repo_test_cases_are_up_to_date() -> None:
    assert fixtures.stale() == []
