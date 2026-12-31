"""Runs the picking rules of the original morning-brief (tools/reference) on made-up input.

The reference files stay unmodified. Its rules read their settings and the clock from module
globals, so each run loads a fresh copy and sets those. The libraries it imports for fetching
and layout are replaced by empty stand-ins, because the rules never use them.
"""

import datetime as dt
import importlib.util
import re
import sys
from types import ModuleType, SimpleNamespace
from typing import Any

from mbtools import REPO

REFERENCE = REPO / "tools" / "reference" / "morning-brief"


def _stand_ins() -> dict[str, ModuleType]:
    names = ("requests", "bs4", "PIL", "settings_local")
    modules: dict[str, Any] = {name: ModuleType(name) for name in names}
    modules["bs4"].BeautifulSoup = modules["bs4"].Comment = modules["PIL"].Image = object
    return modules


def _execute(name: str) -> Any:
    source = importlib.util.spec_from_file_location(name, REFERENCE / f"{name}.py")
    assert source is not None
    assert source.loader is not None
    module = importlib.util.module_from_spec(source)
    source.loader.exec_module(module)
    return module


def load(settings: dict[str, Any], now: str) -> Any:
    """The original `daily` module, with these settings and the clock stopped at `now`."""
    stand_ins = _stand_ins()
    before = {name: sys.modules.get(name) for name in [*stand_ins, "settings"]}
    try:
        sys.modules.update(stand_ins)
        sys.modules["settings"] = _execute("settings")
        daily = _execute("daily")
    finally:
        for name, module in before.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    daily.time = SimpleNamespace(time=lambda: epoch(now))
    daily.TOP_WEIGHT = {w["feed"]: w["weight"] for w in settings["feed_weights"]}
    daily.TOP_CATEGORIES = {c["category"]: c["limit"] for c in settings["category_limits"]}
    daily.BRIEF_FEEDS = settings["brief_feeds"]
    daily.FULL_TEXT_FEEDS = {f["feed"]: f["limit"] for f in settings["full_text_feeds"]}
    daily.READ_MINUTES = settings["reading_minutes"]
    daily.WPM = settings["words_per_minute"]
    daily.FULL_ARTICLES = settings["full_articles"]
    daily.LONG_WORDS = settings["long_words"]
    daily.OPENING_WORDS = settings["opening_words"]
    daily.MAX_WORDS = settings["max_words"]
    never = "|".join(re.escape(word) for word in settings["never_show"])
    daily.JUNK = re.compile(rf"\b({never})\b", re.IGNORECASE)
    return daily


def epoch(iso: str) -> int:
    return int(dt.datetime.fromisoformat(iso).timestamp())


def _items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "id": i["id"],
            "title": i["title"],
            "text": i["text"],
            "content": "",
            "feed": i["feed"],
            "cat": i["category"],
            "link": i["link"],
            "date": epoch(i["published"]),
            "author": "",
            "attributes": None,
        }
        for i in items
    ]


def pick_top(given: dict[str, Any]) -> dict[str, Any]:
    daily = load(given["settings"], given["now"])
    top = daily.pick_top(_items(given["items"]), given["settings"]["top_stories"])
    return {
        "stories": [
            {"id": e["id"], "score": e["score"], "related": [o["id"] for o in e["related"]]}
            for e in top
        ]
    }


def tech_brief(given: dict[str, Any]) -> dict[str, Any]:
    daily = load(given["settings"], given["now"])
    seen = set(given["already_shown_links"])
    brief = daily.tech_brief(_items(given["items"]), seen, given["settings"]["tech_brief"])
    return {"stories": [e["id"] for e in brief]}


def pick_full(given: dict[str, Any]) -> dict[str, Any]:
    daily = load(given["settings"], given["now"])
    saved = [
        {
            "uid": s["id"],
            "title": s["title"],
            "url": s["link"],
            "created": s["saved"],
            "word_count": s["words"],
            "is_archived": s["archived"],
            "zip": b"text" if s["has_text"] else None,
            "site": "",
            "site_name": "",
            "authors": "[]",
        }
        for s in given["saved"]
    ]
    articles, waiting = daily.pick_full(_items(given["items"]), saved, set(given["used_ids"]))
    return {
        "articles": [
            {
                "id": a["key"],
                "source": "saved" if "rest" in a else "feed",
                "words": a["words"],
                "opening_only": bool(a.get("cut")),
            }
            for a in articles
        ],
        "waiting": [a["key"] for a in waiting],
    }
