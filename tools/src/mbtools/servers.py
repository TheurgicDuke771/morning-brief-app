"""Starts, fills, checks and removes the Docker test servers (tools/servers/compose.yaml)."""

import base64
import json
import subprocess
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from mbtools import REPO, site

COMPOSE = REPO / "tools" / "servers" / "compose.yaml"
SITE_DIR = REPO / "tools" / ".cache" / "servers" / "site"
USER, PASSWORD = "test", "test-password"
# FreshRSS replaces these characters in titles with look-alikes. The apps must undo it too.
FRESHRSS_LOOKALIKES = str.maketrans({"\uff06": "&", "\uff1c": "<", "\uff1e": ">"})
SITE = "http://localhost:8480"
FRESHRSS = "http://localhost:8481"
MINIFLUX = "http://localhost:8482"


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


def basic_auth() -> str:
    return "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()


def up() -> None:
    down()  # always start from the same state
    site.write(SITE_DIR)
    compose("up", "--detach", "--wait", "--wait-timeout", "120", "--quiet-pull")
    fill_freshrss()
    fill_miniflux()
    wait_for_posts()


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


READERS: dict[str, Callable[[], list[str]]] = {
    "FreshRSS": freshrss_titles,
    "Miniflux": miniflux_titles,
}


def wait_for_posts(seconds: float = 30) -> None:
    """Miniflux fetches feeds in the background after the refresh call returns."""
    end = time.monotonic() + seconds
    while (problems := check()) and time.monotonic() < end:
        time.sleep(0.5)
    if problems:
        raise ServersError("; ".join(problems))


def check() -> list[str]:
    """What is wrong with the servers' content, as the apps would see it. Empty if nothing."""
    want = sorted(p.title for f in site.FEEDS for p in f.posts)
    problems: list[str] = []
    for name, titles in READERS.items():
        try:
            got = titles()
        except OSError as e:
            problems.append(f"{name}: {e}")
            continue
        if got != want:
            problems.append(f"{name}: expected {want}, got {got}")
    return problems
