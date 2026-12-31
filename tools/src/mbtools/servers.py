"""Starts, fills, checks and removes the Docker test servers (tools/servers/compose.yaml)."""

import base64
import json
import re
import subprocess
import time
from collections.abc import Callable
from http.cookiejar import CookieJar
from typing import Any
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from mbtools import REPO, site

COMPOSE = REPO / "tools" / "servers" / "compose.yaml"
SITE_DIR = REPO / "tools" / ".cache" / "servers" / "site"
TOKENS = REPO / "tools" / ".cache" / "servers" / "tokens.json"
USER, PASSWORD, EMAIL = "test", "test-password", "test@example.com"
WALLABAG_CLIENT_ID, WALLABAG_CLIENT_SECRET = "1_test", "test-secret"
# FreshRSS replaces these characters in titles with look-alikes. The apps must undo it too.
FRESHRSS_LOOKALIKES = str.maketrans({"\uff06": "&", "\uff1c": "<", "\uff1e": ">"})
SITE = "http://localhost:8480"
FRESHRSS = "http://localhost:8481"
MINIFLUX = "http://localhost:8482"
READECK = "http://localhost:8483"
WALLABAG = "http://localhost:8484"
KARAKEEP = "http://localhost:8485"


class ServersError(Exception):
    """Something went wrong with Docker or a server, in words for the command line."""


def compose(*args: str) -> None:
    command = ["docker", "compose", "-f", str(COMPOSE), *args]
    try:
        subprocess.run(command, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError) as e:
        raise ServersError(f"`docker compose {args[0]}` failed. Is Docker running?") from e


def call(method: str, url: str, auth: str = "", body: bytes | None = None) -> str:
    request = Request(url, data=body, method=method, headers={"Authorization": auth})
    with urlopen(request, timeout=20) as response:
        return response.read().decode()


def post_json(url: str, body: dict[str, Any], auth: str = "") -> str:
    headers = {"Authorization": auth, "Content-Type": "application/json"}
    request = Request(url, data=json.dumps(body).encode(), headers=headers)
    with urlopen(request, timeout=20) as response:
        return response.read().decode()


def bearer(server: str) -> str:
    """The token that `up` stored for a server."""
    return f"Bearer {json.loads(TOKENS.read_text())[server]}"


def basic_auth() -> str:
    return "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()


def up() -> None:
    down()  # always start from the same state
    site.write(SITE_DIR)
    compose("up", "--detach", "--wait", "--wait-timeout", "120", "--quiet-pull")
    fill_freshrss()
    fill_miniflux()
    fill_wallabag()
    tokens = {"readeck": fill_readeck(), "karakeep": fill_karakeep()}
    TOKENS.write_text(json.dumps(tokens, indent=2) + "\n")
    wait_for_content()


def down() -> None:
    compose("down", "--volumes", "--remove-orphans")


def fill_freshrss() -> None:
    for command in (
        f"php cli/import-for-user.php --user {USER} --filename /site/feeds.opml",
        f"php cli/actualize-user.php --user {USER}",
        "sh cli/access-permissions.sh --only-userdirs",
    ):
        compose("exec", "--no-TTY", "freshrss", *command.split())


def fill_miniflux() -> None:
    call("POST", f"{MINIFLUX}/v1/import", basic_auth(), site.opml().encode())
    call("PUT", f"{MINIFLUX}/v1/feeds/refresh", basic_auth())


def fill_readeck() -> str:
    """Makes the user, saves the articles and returns an API token."""
    user = f"readeck user -config /config.toml -u {USER} -p {PASSWORD} -email {EMAIL}"
    compose("exec", "--no-TTY", "readeck", *user.split())
    # Only the website hands out tokens without a person agreeing to an OAuth request.
    browser = build_opener(HTTPCookieProcessor(CookieJar()))
    login = urlencode({"username": USER, "password": PASSWORD}).encode()
    browser.open(Request(f"{READECK}/login", login, {"Origin": READECK}), timeout=20).close()
    new_token = Request(f"{READECK}/profile/tokens", b"", {"Origin": READECK})
    with browser.open(new_token, timeout=20) as response:
        page = response.read().decode()
    found = re.search(r'data-clipboard-target="content" value="(\w+)"', page)
    if not found:
        raise ServersError("Readeck: no API token on its token page")
    for post in site.SAVED:
        post_json(f"{READECK}/api/bookmarks", {"url": post.url}, f"Bearer {found[1]}")
    return found[1]


def fill_wallabag() -> None:
    console = ("exec", "--no-TTY", "wallabag", "php", "bin/console", "--env=prod")
    compose(*console, "fos:user:create", USER, EMAIL, PASSWORD)
    # its own command for adding an API client fails in 2.6, and the website needs a person
    client_id, random_id = WALLABAG_CLIENT_ID.split("_")
    grants = 'a:2:{i:0;s:8:"password";i:1;s:13:"refresh_token";}'
    compose(
        *console,
        "doctrine:query:sql",
        "INSERT INTO wallabag_oauth2_clients"
        " (id, random_id, secret, name, redirect_uris, allowed_grant_types) VALUES"
        f" ({client_id}, '{random_id}', '{WALLABAG_CLIENT_SECRET}', 'tests',"
        f" 'a:0:{{}}', '{grants}')",
    )
    auth = wallabag_auth()
    for post in site.SAVED:
        # Wallabag never fetches from private addresses, so it is given the text too.
        entry = {"url": post.url, "title": post.title, "content": post.html}
        post_json(f"{WALLABAG}/api/entries.json", entry, auth)


def wallabag_auth() -> str:
    form = {
        "grant_type": "password",
        "client_id": WALLABAG_CLIENT_ID,
        "client_secret": WALLABAG_CLIENT_SECRET,
        "username": USER,
        "password": PASSWORD,
    }
    reply = json.loads(call("POST", f"{WALLABAG}/oauth/v2/token", body=urlencode(form).encode()))
    return f"Bearer {reply['access_token']}"


def fill_karakeep() -> str:
    """Makes the user, saves the articles and returns an API key."""
    account = {"email": EMAIL, "password": PASSWORD}
    post_json(f"{KARAKEEP}/api/auth/sign-up/email", {"name": USER, **account})
    reply = post_json(
        f"{KARAKEEP}/api/trpc/apiKeys.exchange", {"json": {"keyName": "tests", **account}}
    )
    key = str(json.loads(reply)["result"]["data"]["json"]["key"])
    for post in site.SAVED:
        bookmark = {"type": "link", "url": post.url}
        post_json(f"{KARAKEEP}/api/v1/bookmarks", bookmark, f"Bearer {key}")
    return key


def freshrss_titles() -> list[str]:
    """Titles through the Google Reader API, which the apps use."""
    api = f"{FRESHRSS}/api/greader.php"
    login = urlencode({"Email": USER, "Passwd": PASSWORD}).encode()
    reply = call("POST", f"{api}/accounts/ClientLogin", body=login)
    token = next(line[5:] for line in reply.splitlines() if line.startswith("Auth="))
    stream = f"{api}/reader/api/0/stream/contents/user/-/state/com.google/reading-list?n=100"
    items: list[dict[str, Any]] = json.loads(call("GET", stream, f"GoogleLogin auth={token}"))[
        "items"
    ]
    return sorted(str(i["title"]).translate(FRESHRSS_LOOKALIKES) for i in items)


def miniflux_titles() -> list[str]:
    reply = json.loads(call("GET", f"{MINIFLUX}/v1/entries?limit=100", basic_auth()))
    return sorted(str(e["title"]) for e in reply["entries"])


def readeck_articles() -> dict[str, str]:
    auth = bearer("readeck")
    bookmarks = json.loads(call("GET", f"{READECK}/api/bookmarks", auth))
    return {
        str(b["title"]): call("GET", f"{READECK}/api/bookmarks/{b['id']}/article", auth)
        for b in bookmarks
        if b["has_article"]
    }


def wallabag_articles() -> dict[str, str]:
    reply = json.loads(call("GET", f"{WALLABAG}/api/entries.json", wallabag_auth()))
    return {str(e["title"]): str(e["content"]) for e in reply["_embedded"]["items"]}


def karakeep_articles() -> dict[str, str]:
    url = f"{KARAKEEP}/api/v1/bookmarks?includeContent=true"
    contents = [b["content"] for b in json.loads(call("GET", url, bearer("karakeep")))["bookmarks"]]
    return {str(c["title"]): str(c["htmlContent"]) for c in contents}


FEED_READERS: dict[str, Callable[[], list[str]]] = {
    "FreshRSS": freshrss_titles,
    "Miniflux": miniflux_titles,
}
# title and text of each saved article
SAVED_READERS: dict[str, Callable[[], dict[str, str]]] = {
    "Readeck": readeck_articles,
    "Wallabag": wallabag_articles,
    "Karakeep": karakeep_articles,
}


def wait_for_content(seconds: float = 30) -> None:
    """Miniflux, Readeck and Karakeep fetch in the background after the call returns."""
    end = time.monotonic() + seconds
    while (problems := check()) and time.monotonic() < end:
        time.sleep(0.5)
    if problems:
        raise ServersError("; ".join(problems))


def check() -> list[str]:
    """What is wrong with the servers' content, as the apps would see it. Empty if nothing."""
    problems: list[str] = []
    want = sorted(p.title for f in site.FEEDS for p in f.posts)
    for name, titles in FEED_READERS.items():
        try:
            got = titles()
        except OSError as e:
            problems.append(f"{name}: {e}")
            continue
        if got != want:
            problems.append(f"{name}: expected {want}, got {got}")
    for name, articles in SAVED_READERS.items():
        try:
            problems += [f"{name}: {p}" for p in saved_problems(articles())]
        except OSError as e:
            problems.append(f"{name}: {e}")
    return problems


def saved_problems(got: dict[str, str]) -> list[str]:
    """Compares saved articles (title to text) with the ones that `up` saved."""
    want = {p.title: p.paragraphs for p in site.SAVED}
    if got.keys() != want.keys():
        return [f"expected {sorted(want)}, got {sorted(got)}"]
    return [
        f"text missing from {title!r}"
        for title, paragraphs in want.items()
        if not all(p in got[title] for p in paragraphs)
    ]
