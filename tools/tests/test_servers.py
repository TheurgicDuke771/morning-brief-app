from mbtools import servers, site


def test_saved_articles_cover_every_slug() -> None:
    assert {p.slug for p in site.SAVED} == set(site.SAVED_SLUGS)


def test_saved_problems_finds_missing_articles_and_missing_text() -> None:
    good = {p.title: p.html for p in site.SAVED}
    assert servers.saved_problems(good) == []

    title = site.SAVED[0].title
    assert servers.saved_problems({t: h for t, h in good.items() if t != title})
    assert servers.saved_problems(good | {title: ""}) == [f"text missing from {title!r}"]
