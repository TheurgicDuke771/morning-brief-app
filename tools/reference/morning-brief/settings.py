"""Everything you need to change is in this file. The feed names below are examples: use the names your feeds have in FreshRSS."""
from pathlib import Path

# ---------- where things are ----------
FRESHRSS_CONTAINER = "freshrss"
FRESHRSS_USER = "admin"                       # your FreshRSS user name (its folder in /var/www/FreshRSS/data/users/)
READECK_CONTAINER = "readeck"                 # leave as is if you have no Readeck: it is skipped
READECK_API = "http://127.0.0.1:8000"         # Readeck as this machine reaches it (for marking articles read)
READECK_PUBLIC = "http://readeck.example:8000"  # Readeck as your reader's browser reaches it (for "read the rest" links)
READECK_TOKEN = Path.home() / ".config/morning-brief/readeck-token"
KAVITA_CONTAINER = "kavita"                   # leave as is if you have no Kavita: it is skipped
KAVITA_USER = "admin"                         # your Kavita user name
# What --publish does with the finished PDF (it always stays in out/ too). Use either, both or neither.
PUBLISH_DIR = None                            # a folder to copy it to, e.g. Path.home() / "Sync/ereader"
SEND_COMMAND = None                           # a command to send it, "{pdf}" is the file, e.g.
                                              # ["scp", "-q", "{pdf}", "ereader:/mnt/onboard/Morning Brief/"]

# ---------- the front page ----------
CITY, LAT, LON, TIMEZONE = "London", 51.51, -0.13, "Europe/London"   # used only for the weather
WEATHER_HOURS = ((3, "3 am"), (9, "9 am"), (15, "3 pm"), (21, "9 pm"))
BOOKS, BOOK_DAYS = 3, 90                      # "On the nightstand": books read in the last 90 days

# Your reader's screen: diagonal in inches and pixels (width, height). The page gets the screen's size and shape,
# and every box on it is a share of the page, so the layout follows the screen. Examples:
#   Kobo Clara (BW, Colour) 6, (1072, 1448)    Kobo Libra Colour 7, (1264, 1680)    Kobo Sage 8, (1440, 1920)
#   Kobo Elipsa 2E 10.3, (1404, 1872)          reMarkable Paper Pro 11.8, (1620, 2160)
#   Kindle 6, (1072, 1448)                     Kindle Paperwhite 6.8, (1236, 1648)
#   Kindle Paperwhite (2024), Colorsoft, Oasis 7, (1264, 1680)                      Kindle Scribe 10.2, (1860, 2480)
SCREEN_INCHES, SCREEN_PX = 11.8, (1620, 2160)
PAGE_MM = None           # or a page size in millimetres, e.g. (180, 240), instead of the screen above
TEXT_SCALE = 1.0         # text size: 1.0 keeps the type at its real size on any screen; 1.1 is a tenth larger
FRONT_STORIES = None     # stories under the lead on the front page; None: from the screen size (2 at 11 in, 1 at 6-8 in)

# ---------- length of an issue ----------
READ_MINUTES = 20        # budget for all full articles together, saved ones come first
FULL_ARTICLES = 4
LONG_WORDS = 2300        # a longer saved article (10 min) is cut to its opening
OPENING_WORDS = 450
MAX_WORDS = 1800         # articles taken from feeds are never longer than this
SAVED_DAYS = 10          # saved articles that do not fit wait this long
IMAGES_PER_ARTICLE = 1
TOP_STORIES, TECH_BRIEF, REGIONAL_ITEMS = 6, 5, 4
NOTE_PAGES = 1
WPM = 230                # reading speed, words a minute

# ---------- your feeds (names as FreshRSS shows them; a name matches every feed that starts with it) ----------
# Feeds that carry the full article text, and how many articles each may give per issue.
FULL_TEXT_FEEDS = {"Ars Technica": 2, "The Verge": 2, "Quanta Magazine": 1, "Aeon": 1}
# Feeds for the top stories, with their weight (higher ranks first).
TOP_WEIGHT = {"BBC News": 3, "The Guardian": 3, "NPR": 2.5, "Reuters": 2.5,
              "Ars Technica": 2, "The Verge": 2, "Quanta Magazine": 2}
# At most this many top stories per FreshRSS category (others: 1), and the order they are printed in.
TOP_CATEGORIES = {"News": 4, "Science": 1, "Tech": 2}
# Feeds for "Tech in brief" (two items each at most).
BRIEF_FEEDS = ["Ars Technica", "The Verge", "Engadget", "9to5Mac", "Android Authority", "Tom's Hardware"]

# A section in a second language: headlines from one FreshRSS category. REGIONAL_SCRIPT, if set, keeps only titles
# written in that script. Install a font for it. Some scripts: Arabic [\u0600-\u06ff], Bengali [\u0980-\u09ff],
# Cyrillic [\u0400-\u04ff], Devanagari [\u0900-\u097f], Greek [\u0370-\u03ff], Tamil [\u0b80-\u0bff].
REGIONAL_CATEGORY = None                      # the category's name in FreshRSS; None leaves the section out
REGIONAL_HEADING = "In other languages"
REGIONAL_SCRIPT = None                        # e.g. r"[\u0900-\u097f]"
REGIONAL_FONT = "Noto Serif"                  # e.g. "Noto Serif Devanagari"

# Titles with these words are never printed.
JUNK = (r"\b(deals?|coupons?|promo codes?|% off|discount|save \$?\d+|sale|lowest price|"
        r"gift guide|giveaway|sponsored|wordle|connections hints?|horoscope|crossword|"
        r"strands|quiz|for (just|only) \$)\b|\$\d+ off")

# Private values (user names, addresses) can go in settings_local.py next to this file instead: it is not in git.
try:
    from settings_local import *  # noqa: F401,F403
except ImportError:
    pass

if not PAGE_MM:
    _w, _h = SCREEN_PX
    _mm = SCREEN_INCHES * 25.4 / (_w * _w + _h * _h) ** .5
    PAGE_MM = (round(_w * _mm, 1), round(_h * _mm, 1))
