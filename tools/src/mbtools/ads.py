"""The title rules that filter ads, and their test cases.

The expected results are written by hand. The tests check that the rules in spec/constants.yaml
agree with them.
"""

import re
from typing import Any, cast

from mbtools import SPEC
from mbtools.spec import load

ADS = [
    "Headphones: the best deals this week",
    "Best TV deals for spring",
    "Today's deals",
    "Today\u2019s deals on lamps",
    "Black Friday deals start early",
    "Deal of the Day: a kettle",
    "Get this COUPON before midnight",
    "Sponsored: a lamp for every room",
    "Kettle drops to its lowest price",
    "The gift guide for gardeners",
    "This laptop is 30% off today",
    "Take 15 percent off garden chairs",
    "The Lumen 4 phone is $120 off",
    "Get £1,200.50 off a sofa",
    "Tablet now ₹5,000 off",
    "Save $20 on headphones",
    "Weekend offer: save up to €50",
    "Save 25% on a yearly plan",
    "Two tickets for just £9",
    "The Lumen 4 is now only $199",
]
NEWS = [
    "Velmora signs a trade deal with Astrin",
    "Velmora signs new trade deals",
    "The best trade deals of the decade, ranked",
    "Farmers want the best deal from the new treaty",
    "Clubs rush to finish transfer deals",
    "House sales fall for a third month",
    "Harbour sale approved by the council",
    "Shares close 20% off their peak",
    "Exports rise 30% after the offshore wind boom",
    "Families could save £200 a year, report finds",
    "Volunteers save 40 seals after the storm",
    "Ferry fares rise to $12",
    "Only £9 million left in the flood fund",
    "Dealsbury opens its new library",
    "Crossword setter retires after 50 years",
    "Wordle changes its word list",
]


def is_ad(title: str) -> bool:
    constants = cast(dict[str, Any], load(SPEC / "constants.yaml"))
    words = "|".join(re.escape(w) for w in constants["never_show_words"])
    patterns = [rf"\b({words})\b", *constants["ad_patterns"]]
    return any(re.search(p, title, re.IGNORECASE) for p in patterns)


def cases() -> list[dict[str, Any]]:
    return [
        {"name": title, "input": {"title": title}, "expected": {"ad": ad}}
        for titles, ad in ((ADS, True), (NEWS, False))
        for title in titles
    ]
