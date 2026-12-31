import re
from typing import Any, cast

import pytest

from mbtools import SPEC, ads
from mbtools.spec import load


@pytest.mark.parametrize("title", ads.ADS)
def test_ads_are_caught(title: str) -> None:
    assert ads.is_ad(title)


@pytest.mark.parametrize("title", ads.NEWS)
def test_news_is_kept(title: str) -> None:
    assert not ads.is_ad(title)


def test_every_pattern_is_used_and_portable() -> None:
    constants = cast(dict[str, Any], load(SPEC / "constants.yaml"))
    for pattern in constants["ad_patterns"]:
        assert any(re.search(pattern, t, re.IGNORECASE) for t in ads.ADS), pattern
        assert not re.search(r"\\[wsdWSD]|\(\?P?<[a-zA-Z]", pattern), pattern
