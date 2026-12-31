import xml.etree.ElementTree as ET
from pathlib import Path

from mbtools import servers, site


def test_every_file_parses_and_every_link_leads_to_a_page() -> None:
    files = site.files()
    for path, text in files.items():
        if path.suffix in {".xml", ".opml"}:
            ET.fromstring(text.encode())
    for feed in site.FEEDS:
        assert Path("feeds") / f"{feed.slug}.xml" in files
        for post in feed.posts:
            page = post.url.removeprefix(f"{site.BASE}/").split("?")[0]
            assert Path(page) in files


def test_opml_lists_every_feed_once() -> None:
    root = ET.fromstring(site.opml().encode())
    urls = [o.get("xmlUrl") for o in root.iter("outline") if o.get("xmlUrl")]
    assert sorted(map(str, urls)) == sorted(f"{site.BASE}/feeds/{f.slug}.xml" for f in site.FEEDS)


def test_freshrss_titles_are_restored() -> None:
    assert "Bridge \uff06 path \uff1cnew\uff1e".translate(servers.FRESHRSS_LOOKALIKES) == (
        "Bridge & path <new>"
    )
