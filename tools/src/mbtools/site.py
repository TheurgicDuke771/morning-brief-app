"""The made-up news sites that the test servers subscribe to. Every name in them is invented.

Dates are fixed, so what the servers return doesn't depend on the day the tests run.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import format_datetime
from html import escape
from pathlib import Path

BASE = "http://site.test"  # the name inside the Docker network


@dataclass(frozen=True)
class Post:
    slug: str
    title: str
    published: datetime
    paragraphs: tuple[str, ...]
    link: str = ""

    @property
    def url(self) -> str:
        return self.link or f"{BASE}/articles/{self.slug}.html"

    @property
    def html(self) -> str:
        return "".join(f"<p>{escape(p)}</p>" for p in self.paragraphs)


@dataclass(frozen=True)
class Feed:
    slug: str
    title: str
    category: str
    language: str
    posts: tuple[Post, ...]
    atom: bool = False
    full_text: bool = False


def at(day: int, hour: int) -> datetime:
    return datetime(2026, 12, day, hour, tzinfo=UTC)


FERRY = (
    "The harbour ferry returns on Monday after four months of repairs.",
    "Crews replaced both engines and most of the deck.",
    "Tickets cost the same as before.",
)
LONG = tuple(
    f"Part {n}. The workshop tested the lamp for a week, noting heat, noise and battery life. "
    "Its case opens with one screw, and every part can be replaced at home."
    for n in range(1, 21)
)

FEEDS = (
    Feed(
        "harbour-times",
        "Harbour Times",
        "News",
        "en",
        (
            Post("ferry", "Harbour ferry returns on Monday", at(9, 6), FERRY),
            Post("bridge", "Old bridge & towpath reopen", at(8, 12), ("Walkers came early.",)),
            Post("fair", "Winter fair moves to the quay", at(7, 9), ("Stalls open at ten.",)),
        ),
    ),
    Feed(
        "north-wire",
        "North Wire",
        "News",
        "en",
        (
            # the same article as Harbour Times, through a link with tracking parameters
            Post(
                "ferry-wire",
                "Ferry back in service from Monday",
                at(9, 7),
                FERRY[:1],
                f"{BASE}/articles/ferry.html?utm_source=wire&utm_medium=rss",
            ),
            Post("council", "Council approves the flood wall", at(8, 15), ("Work starts soon.",)),
        ),
        atom=True,
    ),
    Feed(
        "circuit-weekly",
        "Circuit Weekly",
        "Tech",
        "en",
        (
            Post("lamp", "A lamp you can repair", at(9, 5), LONG),
            Post("deal", "Save $20 on headphones", at(8, 8), ("An offer for this week.",)),
        ),
        full_text=True,
    ),
    Feed(
        "el-faro",
        "El Faro del Norte",
        "News",
        "es",
        (
            Post(
                "transbordador",
                "El transbordador del puerto vuelve el lunes",
                at(9, 8),
                ("El barco vuelve tras cuatro meses de reparación.",),
            ),
        ),
    ),
)


# the articles saved to the read-later servers: long, short, and in Spanish
SAVED_SLUGS = ("lamp", "ferry", "transbordador")
SAVED = tuple(p for f in FEEDS for p in f.posts if p.slug in SAVED_SLUGS)


def rss(feed: Feed) -> str:
    items = "".join(
        f"<item><title>{escape(p.title)}</title><link>{escape(p.url)}</link>"
        f'<guid isPermaLink="false">{feed.slug}/{p.slug}</guid>'
        f"<pubDate>{format_datetime(p.published)}</pubDate>"
        f"<description>{escape(p.paragraphs[0])}</description>"
        + (f"<content:encoded>{escape(p.html)}</content:encoded>" if feed.full_text else "")
        + "</item>"
        for p in feed.posts
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
        f"<title>{escape(feed.title)}</title><link>{BASE}/</link><description>Test feed"
        f"</description><language>{feed.language}</language>{items}</channel></rss>\n"
    )


def atom(feed: Feed) -> str:
    entries = "".join(
        f'<entry><title>{escape(p.title)}</title><link href="{escape(p.url)}"/>'
        f"<id>urn:mb-test:{feed.slug}:{p.slug}</id><updated>{p.published.isoformat()}</updated>"
        f"<summary>{escape(p.paragraphs[0])}</summary></entry>"
        for p in feed.posts
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{feed.language}">'
        f"<title>{escape(feed.title)}</title><id>urn:mb-test:{feed.slug}</id>"
        f"<updated>{max(p.published for p in feed.posts).isoformat()}</updated>"
        f"<author><name>{escape(feed.title)}</name></author>{entries}</feed>\n"
    )


def page(feed: Feed, post: Post) -> str:
    title = escape(post.title)
    return (
        f'<!doctype html>\n<html lang="{feed.language}"><head><meta charset="utf-8">'
        f"<title>{title}</title></head><body><nav><a href='/'>Home</a></nav>"
        f"<article><h1>{title}</h1>{post.html}</article></body></html>\n"
    )


def opml() -> str:
    groups = ""
    for category in sorted({f.category for f in FEEDS}):
        feeds = "".join(
            f'<outline type="rss" text="{escape(f.title)}" title="{escape(f.title)}" '
            f'xmlUrl="{BASE}/feeds/{f.slug}.xml"/>'
            for f in FEEDS
            if f.category == category
        )
        groups += f'<outline text="{category}" title="{category}">{feeds}</outline>'
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<opml version="2.0"><head><title>Test feeds'
        f"</title></head><body>{groups}</body></opml>\n"
    )


def files() -> dict[Path, str]:
    result = {Path("feeds.opml"): opml()}
    for feed in FEEDS:
        result[Path("feeds") / f"{feed.slug}.xml"] = atom(feed) if feed.atom else rss(feed)
        for post in feed.posts:
            if not post.link:
                result[Path("articles") / f"{post.slug}.html"] = page(feed, post)
    return result


def write(root: Path) -> None:
    for path, text in files().items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
