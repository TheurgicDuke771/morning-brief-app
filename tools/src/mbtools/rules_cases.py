"""Test cases for the Rules picker: made-up stories, and what the original morning-brief picks.

Every feed, place and person here is invented. Items are listed newest first, as the original's
query returns them, and no two share a publishing time, so its ties resolve the same way as the
apps' tie-break (score, then newest, then ID).
"""

import datetime as dt
from collections.abc import Callable
from typing import Any, cast

from mbtools import SPEC, reference
from mbtools.rng import take
from mbtools.spec import load

NOW = dt.datetime(2027, 3, 10, 7, 0, tzinfo=dt.UTC)
Item = dict[str, Any]


def settings(**changes: Any) -> dict[str, Any]:
    constants = cast(dict[str, Any], load(SPEC / "constants.yaml"))
    issue = constants["issue"]
    return {
        "feed_weights": [
            {"feed": "Harbour Times", "weight": 3.0},
            {"feed": "North Wire", "weight": 3.0},
            {"feed": "Civic Radio", "weight": 2.5},
            {"feed": "Circuit Weekly", "weight": 2.0},
            {"feed": "Tidepool Science", "weight": 2.0},
        ],
        "category_limits": [
            {"category": "News", "limit": 4},
            {"category": "Science", "limit": 1},
            {"category": "Tech", "limit": 2},
        ],
        "brief_feeds": ["Circuit Weekly", "Gadget Post", "Handset Daily"],
        "full_text_feeds": [
            {"feed": "Circuit Weekly", "limit": 2},
            {"feed": "Long Read Club", "limit": 1},
        ],
        "never_show": constants["never_show_words"],
        "top_stories": 6,
        "tech_brief": 5,
        "reading_minutes": issue["reading_minutes"],
        "words_per_minute": issue["words_per_minute"],
        "full_articles": issue["full_articles"],
        "long_words": issue["long_words"],
        "opening_words": issue["opening_words"],
        "max_words": issue["max_words"],
        **changes,
    }


def ago(hours: float) -> str:
    return (NOW - dt.timedelta(hours=hours)).isoformat()


def item(
    id: str, feed: str, category: str, hours: float, title: str, text: str, link: str = ""
) -> Item:
    return {
        "id": id,
        "title": title,
        "text": text,
        "feed": feed,
        "category": category,
        "link": link or f"https://example.com/{id}",
        "published": ago(hours),
    }


def given(items: list[Item], **extra: Any) -> dict[str, Any]:
    newest_first = sorted(items, key=lambda i: str(i["published"]), reverse=True)
    return {"now": NOW.isoformat(), "settings": settings(), "items": newest_first, **extra}


# ---------- top stories ----------
def top_cases() -> dict[str, tuple[str, dict[str, Any]]]:
    ht, nw, cr = "Harbour Times", "North Wire", "Civic Radio"
    cw, ts = "Circuit Weekly", "Tidepool Science"
    ferry = "https://example.com/ferry"
    return {
        "no-items": ("Nothing in, nothing out.", given([])),
        "weight-and-age": (
            "Score is the feed's weight minus a point per day: an older story from a heavier "
            "feed can still lead.",
            given(
                [
                    item(
                        "a",
                        cr,
                        "News",
                        1,
                        "Library opens late",
                        "Readers may borrow books until ten at night.",
                    ),
                    item(
                        "b",
                        ht,
                        "News",
                        6,
                        "Bridge repainted",
                        "Painters finished the east side on Tuesday.",
                    ),
                    item(
                        "c",
                        nw,
                        "News",
                        30,
                        "Market moves",
                        "Stalls now stand along the canal instead.",
                    ),
                ]
            ),
        ),
        "left-out": (
            "Left out: a feed with no weight, a never-show word in any letter case, and text of "
            "30 characters or fewer. 31 characters is enough.",
            given(
                [
                    item("no-weight", "Garden Gate", "News", 1, "Roses early", "x" * 60),
                    item(
                        "junk",
                        ht,
                        "News",
                        2,
                        "COUPONS for every kitchen",
                        "Kettles and lamps. " * 4,
                    ),
                    item("part-word", ht, "News", 3, "Couponsbury fair", "A village fair. " * 4),
                    item("text-30", nw, "News", 4, "Too short", "y" * 30),
                    item("text-31", nw, "News", 5, "Long enough", "z" * 31),
                ]
            ),
        ),
        "text-length-in-code-points": (
            "Text length counts Unicode code points. 30 emoji are too short, although they are "
            "60 UTF-16 units. 16 letters each with a combining accent are 32 code points, long "
            "enough, although they show as 16 characters.",
            given(
                [
                    item("emoji-30", ht, "News", 1, "Emoji", "\U0001f600" * 30),
                    item("accents-32", nw, "News", 2, "Accents", "e\u0301" * 16),
                ]
            ),
        ),
        "feed-name-prefix": (
            "A setting matches every feed whose name starts with it, and only at the start.",
            given(
                [
                    item("starts", "Harbour Times - World", "News", 1, "One", "m" * 40),
                    item("inside", "The Harbour Times", "News", 2, "Two", "n" * 40),
                ]
            ),
        ),
        "same-link-in-two-feeds": (
            "The same link again is one story: the newest copy stays and gains 1.5 points for "
            "each other copy.",
            given(
                [
                    item(
                        "copy-1",
                        cr,
                        "News",
                        1,
                        "Ferry",
                        "The ferry sails at noon from today.",
                        ferry,
                    ),
                    item(
                        "copy-2",
                        ht,
                        "News",
                        2,
                        "Ferry",
                        "The ferry sails at noon every day now.",
                        ferry,
                    ),
                    item(
                        "copy-3",
                        nw,
                        "News",
                        3,
                        "Ferry",
                        "The ferry sails at noon, not at one.",
                        ferry,
                    ),
                    item(
                        "other",
                        ht,
                        "News",
                        4,
                        "Clock tower",
                        "Its bell will ring again after repairs.",
                    ),
                ]
            ),
        ),
        "related-by-rare-words": (
            "Two stories sharing four uncommon words are the same story. Only the better one is "
            "printed, and it lists the other. Three shared words are not enough.",
            given(
                [
                    item("lead", ht, "News", 1, "Storm floods", "harbour villages evacuated dawn"),
                    item(
                        "twin",
                        nw,
                        "News",
                        2,
                        "Storm floods",
                        "evacuated villages stay empty overnight",
                    ),
                    item("three", cr, "News", 3, "Storm", "villages evacuated in a planned drill"),
                ]
            ),
        ),
        "related-by-running-name": (
            "A name in four titles is one of the day's big stories, and joins stories that share "
            "nothing else. Names match on their first four letters.",
            given(
                [
                    item(
                        "n1",
                        ht,
                        "News",
                        1,
                        "Velmora votes",
                        "ballots are being counted slowly tonight",
                    ),
                    item(
                        "n2",
                        nw,
                        "News",
                        2,
                        "Velmoran minister quits",
                        "a surprise resignation before breakfast",
                    ),
                    item(
                        "n3",
                        cr,
                        "News",
                        3,
                        "Trains halted in Velmora",
                        "a signal fault is blamed for the delay",
                    ),
                    item(
                        "n4",
                        ht,
                        "News",
                        4,
                        "Velmorans celebrate",
                        "fireworks lit the riverbank until late",
                    ),
                    item(
                        "n5",
                        nw,
                        "News",
                        5,
                        "Orchard prices climb",
                        "growers expect fewer apples this autumn",
                    ),
                ]
            ),
        ),
        "name-in-three-titles": (
            "Three titles are not enough to make a name one of the day's big stories.",
            given(
                [
                    item(
                        "n1",
                        ht,
                        "News",
                        1,
                        "Velmora votes",
                        "ballots are being counted slowly tonight",
                    ),
                    item(
                        "n2",
                        nw,
                        "News",
                        2,
                        "Velmoran minister quits",
                        "a surprise resignation before breakfast",
                    ),
                    item(
                        "n3",
                        cr,
                        "News",
                        3,
                        "Trains halted in Velmora",
                        "a signal fault is blamed for the delay",
                    ),
                ]
            ),
        ),
        "limits-and-order": (
            "At most 4 News, 2 Tech and 1 Science, and 1 from a category with no limit of its "
            "own. Printed by category in the settings' order, others last, best first in each.",
            given(
                [
                    item("t1", cw, "Tech", 1, "Tiny chip", "quartz" * 6),
                    item("t2", cw, "Tech", 2, "Loud fan", "basalt" * 6),
                    item("t3", cw, "Tech", 3, "Flat cable", "gypsum" * 6),
                    item("s1", ts, "Science", 4, "Slow comet", "marble" * 6),
                    item("s2", ts, "Science", 5, "Blue moss", "pumice" * 6),
                    item("o1", ht, "Food", 6, "Rye bread", "walnut" * 6),
                    item("o2", ht, "Food", 7, "Plum jam", "almond" * 6),
                    item("n1", ht, "News", 8, "Kite race", "cobalt" * 6),
                ]
            ),
        ),
        "stops-at-six": (
            "Six stories at most, even when the limits of the categories allow more.",
            given(
                [
                    item(f"c{n}", ht, f"Category {n}", n, title, chr(96 + n) * 40)
                    for n, title in enumerate(
                        ["Kite", "Lamp", "Moss", "Nest", "Oven", "Pond", "Quay", "Raft"], start=1
                    )
                ]
            ),
        ),
        "busy-day": (
            "Sixty generated stories from every feed, for the rules working together.",
            given(busy_day(60)),
        ),
    }


def busy_day(count: int) -> list[Item]:
    places = ["Velmora", "Astrin", "Corwick", "Dunmere", "Eskham", "Farrowby"]
    subjects = ["council", "ferry", "orchard", "railway", "museum", "harvest", "reservoir", "choir"]
    events = ["reopens", "delayed", "wins funding", "faces protest", "sets record", "closes early"]
    details = [
        "officials promised answers within weeks",
        "volunteers gathered before sunrise with lanterns",
        "engineers traced the fault to a cracked valve",
        "neighbours described months of quiet planning",
        "the budget doubled after a second survey",
        "critics called the timetable unrealistic",
        "visitors queued along the embankment",
        "teachers brought three hundred pupils",
    ]
    feeds = [
        ("Harbour Times - World", "News"),
        ("North Wire", "News"),
        ("Civic Radio", "News"),
        ("Circuit Weekly", "Tech"),
        ("Tidepool Science", "Science"),
        ("Garden Gate", "Food"),
    ]
    draws = iter(take(20270310, count * 7))
    items: list[Item] = []
    for n in range(count):
        place, subject, event, first, second, source, minutes = (next(draws) for _ in range(7))
        feed, category = feeds[source % len(feeds)]
        name, thing = places[place % len(places)], subjects[subject % len(subjects)]
        text = f"In {name}, {details[first % 8]}. At the {thing}, {details[second % 8]}."
        # 25 minutes apart, plus up to 20, so no two are published at the same time
        hours = (n * 25 + minutes % 20) / 60
        title = f"{name} {thing} {events[event % 6]}"
        items.append(item(f"busy-{n:02}", feed, category, hours, title, text))
    return items


# ---------- tech in brief ----------
def brief_cases() -> dict[str, tuple[str, dict[str, Any]]]:
    gp, hd, cw = "Gadget Post", "Handset Daily", "Circuit Weekly"

    def tech(id: str, feed: str, hours: float, title: str = "New lamp") -> Item:
        return item(id, feed, "Tech", hours, title, "")

    return {
        "newest-two-per-feed": (
            "The newest two from each feed, in order of time. Feeds not in the list are left out.",
            given(
                [
                    tech("g1", gp, 1),
                    tech("g2", gp, 2),
                    tech("g3", gp, 3),
                    tech("other", "Harbour Times", 4),
                    tech("h1", hd, 5),
                ],
                already_shown_links=[],
            ),
        ),
        "name-anywhere": (
            "Unlike top stories, a feed matches when its name contains the setting anywhere.",
            given([tech("inside", "The Gadget Post: Phones", 1)], already_shown_links=[]),
        ),
        "left-out": (
            "Left out: links already in the issue, a link seen earlier in this list, and "
            "never-show words. They don't use up a feed's two places.",
            given(
                [
                    tech("shown", gp, 1),
                    tech("junk", gp, 2, "Sponsored: a lamp"),
                    tech("g1", gp, 3),
                    {**tech("repeat", hd, 4), "link": "https://example.com/g1"},
                    tech("g2", gp, 5),
                    tech("g3", gp, 6),
                ],
                already_shown_links=["https://example.com/shown"],
            ),
        ),
        "stops-at-five": (
            "Five items at most.",
            given(
                [
                    tech(f"{f[0].lower()}{n}", f, n * 3 + k)
                    for n in (1, 2)
                    for k, f in enumerate((gp, hd, cw))
                ],
                already_shown_links=[],
            ),
        ),
    }


# ---------- full articles ----------
def full_cases() -> dict[str, tuple[str, dict[str, Any]]]:
    cw, lr = "Circuit Weekly", "Long Read Club"

    def saved(id: str, days: float, words: int | None, **changes: Any) -> Item:
        return {
            "id": id,
            "title": f"Saved {id}",
            "link": f"https://example.com/{id}",
            "saved": ago(days * 24),
            "words": words,
            "archived": False,
            "has_text": True,
            **changes,
        }

    def article(id: str, feed: str, hours: float, words: int, word: str = "lantern") -> Item:
        text = " ".join([word] * words)
        return item(id, feed, "Tech", hours, f"Article {id}", text)

    def full(items: list[Item], saves: list[Item], used: list[str] | None = None) -> dict[str, Any]:
        return given(items, saved=saves, used_ids=used or [])

    return {
        "saved-first-oldest-first": (
            "Saved articles come before feed articles, longest-saved first.",
            full(
                [article("feed", cw, 1, 500)],
                [saved("new", 1, 600), saved("old", 5, 700)],
            ),
        ),
        "long-saved-article-is-cut": (
            "Over 2,300 words only the opening is printed, and it costs 450 words of the budget. "
            "2,300 is still printed in full.",
            full([], [saved("exactly", 3, 2300), saved("over", 2, 2301)]),
        ),
        "over-budget-waits": (
            "The budget is 20 minutes at 230 words, 4,600 words. An article that doesn't fit "
            "waits, and a shorter one after it can still get in.",
            full(
                [],
                [
                    saved("a", 5, 2000),
                    saved("b", 4, 2000),
                    saved("too-long", 3, 601),
                    saved("fits", 2, 600),
                ],
            ),
        ),
        "four-articles": (
            "Four articles at most; further saved ones wait and there is no room for feeds.",
            full(
                [article("feed", cw, 1, 500)],
                [saved(f"s{n}", 9 - n, 100) for n in range(1, 6)],
            ),
        ),
        "saved-left-out": (
            "Left out, and not waiting either: archived, already used, no word count, no text.",
            full(
                [],
                [
                    saved("archived", 5, 500, archived=True),
                    saved("used", 4, 500),
                    saved("no-count", 3, None),
                    saved("no-text", 2, 500, has_text=False),
                    saved("good", 1, 500),
                ],
                ["used"],
            ),
        ),
        "feed-left-out": (
            "Left out: feeds not listed, 3,000 characters or fewer, over 1,800 words, and used "
            "ones. 3,001 characters and 1,800 words are allowed.",
            full(
                [
                    article("unlisted", "Garden Gate", 1, 500),
                    {**article("chars-3000", cw, 2, 1), "text": "a" * 3000},
                    {**article("chars-3001", cw, 3, 1), "text": "b" * 3001},
                    article("words-1801", lr, 4, 1801, "at"),
                    article("used", cw, 5, 500),
                    article("words-1800", lr, 6, 1800, "at"),
                ],
                [],
                ["used"],
            ),
        ),
        "newest-day-then-longest": (
            "Newest day first, days changing at midnight UTC, and the longest first within a day. "
            "At most two from this feed.",
            full(
                [
                    article("today-short", cw, 1, 450),
                    article("today-long", cw, 6, 700),
                    article("yesterday", cw, 8, 900),
                ],
                [],
            ),
        ),
        "saved-and-in-a-feed": (
            "A feed article already printed as a saved one is left out, ignoring everything after "
            "the ? in the feed's link.",
            full(
                [
                    {**article("same", cw, 1, 500), "link": "https://example.com/s?utm_source=x"},
                    article("different", cw, 2, 500),
                ],
                [saved("s", 1, 500)],
            ),
        ),
    }


FILES: dict[
    str,
    tuple[
        Callable[[], dict[str, tuple[str, dict[str, Any]]]],
        Callable[[dict[str, Any]], dict[str, Any]],
    ],
] = {
    "top-stories.json": (top_cases, reference.pick_top),
    "tech-brief.json": (brief_cases, reference.tech_brief),
    "full-articles.json": (full_cases, reference.pick_full),
}


def build(file: str) -> list[dict[str, Any]]:
    cases, run = FILES[file]
    return [
        {"name": name, "note": note, "input": given, "expected": run(given)}
        for name, (note, given) in cases().items()
    ]
