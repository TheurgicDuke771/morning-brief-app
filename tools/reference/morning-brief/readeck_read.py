#!/usr/bin/env python3
"""Marks saved articles as read in Readeck once they have been printed in full.

mark(uids): called by paper.py and daily.py with --publish. What cannot be marked now (Readeck down,
  not connected yet) waits in readeck-read-queue.json and is tried again with the next issue.
--connect: asks Readeck for access; you approve it in the browser (the link is valid for 5 minutes).
--flush: tries the waiting ones now.   --mark UID...: marks these.
Only sets the reading progress to 100 %. Never archives or deletes. Access can be withdrawn in Readeck: profile,
Connected applications. The access key is kept in READECK_TOKEN (settings.py), readable only by you.
"""
import json, os, sys, time
from pathlib import Path
import requests
from settings import READECK_API as BASE, READECK_PUBLIC as PUBLIC, READECK_TOKEN as TOKEN

QUEUE = Path(__file__).resolve().parent / "readeck-read-queue.json"


def _save(uids):
    tmp = QUEUE.with_suffix(".tmp")
    tmp.write_text(json.dumps(uids))
    tmp.replace(QUEUE)


def mark(uids):
    """Returns (number marked, message or None). Never raises: a PDF must not fail over this."""
    try:
        todo = list(dict.fromkeys((json.loads(QUEUE.read_text()) if QUEUE.exists() else []) + list(uids)))
        if not todo:
            return 0, None
        _save(todo)
        if not Path(TOKEN).exists():
            return 0, f"Readeck not connected, {len(todo)} waiting"
        head, left, why = {"Authorization": "Bearer " + Path(TOKEN).read_text().strip()}, [], None
        for uid in todo:
            try:
                r = requests.patch(f"{BASE}/api/bookmarks/{uid}", json={"read_progress": 100}, headers=head, timeout=20)
                if r.status_code not in (200, 202, 204, 404):       # 404: deleted in Readeck, nothing left to mark
                    left.append(uid)
                    why = f"HTTP {r.status_code}"
            except requests.RequestException as e:
                left.append(uid)
                why = type(e).__name__
        _save(left)
        return len(todo) - len(left), f"Readeck: {len(left)} not marked as read ({why})" if left else None
    except Exception as e:
        return 0, f"Readeck: not marked as read ({type(e).__name__})"


def connect():
    c = requests.post(f"{BASE}/api/oauth/client", timeout=20, json=dict(
        client_name="Morning Brief", client_uri="https://example.com/", software_id="morning-brief", software_version="1",
        grant_types=["urn:ietf:params:oauth:grant-type:device_code"]))
    c.raise_for_status()
    cid = c.json()["client_id"]
    d = requests.post(f"{BASE}/api/oauth/device", json=dict(client_id=cid, scope="bookmarks:write"), timeout=20)
    d.raise_for_status()
    d = d.json()
    url = (d.get("verification_uri_complete") or d["verification_uri"]).replace(BASE, PUBLIC)
    print("open:", url, "code:", d["user_code"], flush=True)
    end, wait = time.time() + d.get("expires_in", 300), d.get("interval", 5)
    while time.time() < end:
        time.sleep(wait)
        r = requests.post(f"{BASE}/api/oauth/token", timeout=20, json=dict(
            grant_type="urn:ietf:params:oauth:grant-type:device_code", client_id=cid, device_code=d["device_code"]))
        j = r.json() if "json" in r.headers.get("content-type", "") else {}
        if j.get("access_token"):
            Path(TOKEN).parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(j["access_token"])
            print("connected; waiting articles:", mark([]))
            return 0
        if j.get("error") == "slow_down":
            wait += 5
        elif j.get("error") != "authorization_pending":
            print("not approved:", j.get("error") or r.status_code)
            return 1
    print("the link ran out")
    return 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--connect"]:
        sys.exit(connect())
    if sys.argv[1:] == ["--flush"] or sys.argv[1:2] == ["--mark"]:
        print(mark(sys.argv[2:]))
    else:
        print(__doc__)
