#!/usr/bin/env python3
"""The plain daily reading PDF, and the collectors and rules that paper.py uses too.

  daily.py             build out/Morning Brief <date>.pdf and change nothing else
  daily.py --publish   also remember which articles were used, so they are not repeated,
                       mark saved articles printed in full as read in Readeck, and hand the PDF on (PUBLISH_DIR, SEND_COMMAND)

Sources: FreshRSS (a read-only query inside its container) and Readeck (a temporary copy of its database).
Stories are chosen by the rules in pick_*(). Settings are in settings.py.
"""
import argparse, collections, datetime as dt, html, io, json, os, re, shutil
import sqlite3, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup, Comment
from PIL import Image

import settings as S
from settings import (FRESHRSS_CONTAINER, FRESHRSS_USER, READECK_CONTAINER, READECK_PUBLIC, PUBLISH_DIR, SEND_COMMAND,
                      PAGE_MM, READ_MINUTES, FULL_ARTICLES, LONG_WORDS, OPENING_WORDS, MAX_WORDS, SAVED_DAYS,
                      IMAGES_PER_ARTICLE, TOP_STORIES, TECH_BRIEF, REGIONAL_ITEMS, NOTE_PAGES, WPM, FULL_TEXT_FEEDS,
                      TOP_WEIGHT, TOP_CATEGORIES, BRIEF_FEEDS, REGIONAL_CATEGORY, REGIONAL_HEADING, REGIONAL_SCRIPT,
                      REGIONAL_FONT)

HERE = Path(__file__).resolve().parent
STATE = HERE / "state.json"
OUT = HERE / "out"
JUNK = re.compile(S.JUNK, re.I)
STOP = set("the and for with that this from have has had was were are will its his her their they "
           "after over into about more than what when who how why new says said year years could "
           "would first last been but not out off all can may just now amid while near two three "
           "one people some other being under where which against before during many most".split())


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw).stdout


# ---------- sources ----------
PHP = r"""<?php
$d=new PDO("sqlite:/var/www/FreshRSS/data/users/__USER__/db.sqlite",null,null,
  [PDO::SQLITE_ATTR_OPEN_FLAGS=>PDO::SQLITE_OPEN_READONLY]);
$q=$d->query("select e.id,e.title,e.author,e.content,e.link,e.date,e.is_read,e.attributes,
  f.name as feed,c.name as cat from entry e join feed f on f.id=e.id_feed
  left join category c on c.id=f.category where e.date>".(time()-__SECONDS__)." order by e.date desc");
echo json_encode($q->fetchAll(PDO::FETCH_ASSOC),JSON_INVALID_UTF8_SUBSTITUTE);"""


def feed_items(hours):
    if not re.fullmatch(r"[\w.@-]+", FRESHRSS_USER):
        sys.exit("FRESHRSS_USER in settings.py does not look like a user name")
    php = PHP.replace("__USER__", FRESHRSS_USER).replace("__SECONDS__", str(int(hours * 3600)))
    raw = run(["docker", "exec", "-i", "-u", "www-data", FRESHRSS_CONTAINER, "php"], input=php.encode())
    items = []
    for e in json.loads(raw):
        for k in ("title", "feed", "link", "author"):
            e[k] = html.unescape(html.unescape(e[k] or "")).strip()
        e["author"] = e["author"].strip("; ").replace(";", ", ")
        e["text"] = BeautifulSoup(e["content"] or "", "lxml").get_text(" ", strip=True)
        e["date"] = int(e["date"])
        e["cat"] = e["cat"] or ""
        items.append(e)
    return items


def saved_articles(days):
    tmp = Path(tempfile.mkdtemp(prefix="readeck-"))
    try:
        run(["docker", "cp", f"{READECK_CONTAINER}:/readeck/data/.", str(tmp)])
        c = sqlite3.connect(tmp / "db.sqlite3")
        c.row_factory = sqlite3.Row
        since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%d")
        rows = [dict(r) for r in c.execute(
            "select uid,created,url,title,site,site_name,authors,word_count,is_archived,file_path "
            "from bookmark where created>=? order by created desc", (since,))]
        for r in rows:
            r["zip"] = None
            hit = list((tmp / "bookmarks").rglob(Path(r["file_path"] or "-").name + "*"))
            if hit and hit[0].is_file():
                r["zip"] = hit[0].read_bytes()
        c.close()
        return rows
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def regional(items, n=REGIONAL_ITEMS):
    """Headlines of the second-language section, two per feed at most."""
    if not REGIONAL_CATEGORY:
        return []
    out, per = [], collections.Counter()
    for e in items:
        if e["cat"] == REGIONAL_CATEGORY and (not REGIONAL_SCRIPT or re.search(REGIONAL_SCRIPT, e["title"])) and len(e["text"]) > 40 and per[e["feed"]] < 2:
            per[e["feed"]] += 1
            out.append(e)
    return out[:n]


def tech_brief(items, seen, n=TECH_BRIEF):
    out, per = [], collections.Counter()
    for e in items:
        src = next((b for b in BRIEF_FEEDS if b in e["feed"]), None)
        if src and e["link"] not in seen and per[src] < 2 and not JUNK.search(e["title"]):
            per[src] += 1
            seen.add(e["link"])
            out.append(e)
    return out[:n]


# ---------- picking (rules) ----------
def match(name, table):
    return next((v for k, v in table.items() if name.startswith(k)), None)


def words(e):
    t = e["title"] + " " + e["text"][:300]
    return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'’-]{3,}", t)} - STOP


COMMON_NAMES = set("trump trumps president white house congress senate court supreme america american "
                   "americans united states monday tuesday wednesday thursday friday saturday sunday "
                   "january february march april june july august september october november december "
                   "google apple democrats republicans democratic republican york times".split())


def name_table(pool):
    """Proper names per story. Titles Capitalise Every Word, so a word is a name
    only if none of today's summaries writes it in lower case."""
    lower = {w for e in pool for w in re.findall(r"\b[a-z]{4,}", e["text"][:600])}
    forms = lambda t: {w.lower() for w in re.findall(r"\b[A-Z][a-z]{3,}", t)} - lower - COMMON_NAMES - STOP
    # four letters, so that Cuba, Cuban and Cubans are one name
    return {id(e): {w[:4] for w in forms(e["title"])} for e in pool}, \
           {id(e): {w[:4] for w in forms(e["title"] + " " + e["text"][:600])} for e in pool}


def pick_top(items, n=TOP_STORIES):
    """Stories that several feeds or several recent articles talk about rank first."""
    pool = [e for e in items if match(e["feed"], TOP_WEIGHT) and not JUNK.search(e["title"])
            and len(e["text"]) > 30]
    seen = {}
    for e in pool:
        if e["link"] in seen:
            seen[e["link"]]["extra"] += 1.5
        else:
            e["extra"] = 0
            seen[e["link"]] = e
    pool = list(seen.values())
    freq = collections.Counter(w for e in pool for w in words(e))
    rare = {id(e): {w for w in words(e) if freq[w] <= max(4, len(pool) // 8)} for e in pool}
    in_title, anywhere = name_table(pool)
    freq = collections.Counter(w for e in pool for w in in_title[id(e)])
    running = {w for w, k in freq.items() if k >= 4}      # today's big stories

    def same(a, b):
        return (len(rare[id(a)] & rare[id(b)]) >= 4
                or bool(anywhere[id(a)] & anywhere[id(b)] & running & (in_title[id(a)] | in_title[id(b)])))
    now = time.time()
    for e in pool:
        e["related"] = [o for o in pool if o is not e and same(e, o)]
        e["score"] = (match(e["feed"], TOP_WEIGHT) + e["extra"] + 1.5 * min(len(e["related"]), 4)
                      - (now - e["date"]) / 86400)
    chosen, used, per = [], set(), collections.Counter()
    for e in sorted(pool, key=lambda e: -e["score"]):
        if id(e) in used or per[e["cat"]] >= TOP_CATEGORIES.get(e["cat"], 1):
            continue
        chosen.append(e)
        per[e["cat"]] += 1
        used.add(id(e))
        used.update(id(o) for o in e["related"])
        if len(chosen) == n:
            break
    order = {c: i for i, c in enumerate(TOP_CATEGORIES)}
    return sorted(chosen, key=lambda e: (order.get(e["cat"], len(order)), -e["score"]))


def pick_full(items, saved, used):
    """Returns (articles for this issue, saved articles that wait for another day)."""
    out, waiting, left = [], [], READ_MINUTES * WPM
    for r in sorted(saved, key=lambda r: r["created"]):      # oldest first, so none is forgotten
        if r["uid"] in used or r["is_archived"] or not r["word_count"] or not r["zip"]:
            continue
        a = dict(key=r["uid"], title=r["title"], link=r["url"], zip=r["zip"],
                 source=r["site_name"] or r["site"], author=authors(r["authors"]),
                 why="you saved this", words=r["word_count"], cut=r["word_count"] > LONG_WORDS,
                 rest=READECK_PUBLIC.rstrip("/") + "/bookmarks/" + r["uid"])
        cost = OPENING_WORDS if a["cut"] else a["words"]
        if len(out) >= FULL_ARTICLES or cost > left:
            waiting.append(a)
            continue
        left -= cost
        out.append(a)
    have = {a["link"].split("?")[0] for a in out}
    per = collections.Counter()
    cand = [e for e in items if match(e["feed"], FULL_TEXT_FEEDS) and len(e["text"]) > 3000
            and len(e["text"].split()) <= MAX_WORDS
            and not JUNK.search(e["title"]) and str(e["id"]) not in used]
    # newest day first, longer pieces first within a day
    cand.sort(key=lambda e: (-(e["date"] // 86400), -min(len(e["text"]), 15000)))
    for e in cand:
        src = next(k for k in FULL_TEXT_FEEDS if e["feed"].startswith(k))
        if len(out) >= FULL_ARTICLES:
            break
        n = len(e["text"].split())
        if per[src] >= FULL_TEXT_FEEDS[src] or e["link"].split("?")[0] in have or n > left:
            continue
        left -= n
        per[src] += 1
        out.append(dict(key=str(e["id"]), title=e["title"], link=e["link"], body=e["content"],
                        source=src, author=e["author"], why="", words=len(e["text"].split()),
                        lead=lead_image(e)))
    return out, waiting


def lead_image(e):
    try:
        for x in json.loads(e["attributes"] or "{}").get("enclosures", []):
            if x.get("medium") == "image" or x.get("type", "").startswith("image/"):
                return x["url"]
    except (ValueError, AttributeError):
        pass


def authors(v):
    try:
        v = json.loads(v or "[]")
    except ValueError:
        return ""
    if not isinstance(v, list):
        return ""
    v = list(dict.fromkeys(v))
    return ", ".join(v[:3]) + (f" and {len(v) - 3} others" if len(v) > 3 else "")


# ---------- article clean-up ----------
KEEP = {"p", "h2", "h3", "h4", "blockquote", "ul", "ol", "li", "em", "i", "strong", "b", "a",
        "figure", "figcaption", "img", "br", "sup", "sub", "code", "pre", "table", "tr", "td",
        "th", "tbody", "thead", "hr"}


CLUTTER = re.compile(r"^(pinned|latest|updated|advertisement|share full article|"
                     r"(updated )?\d+ (seconds?|minutes?|hours?) ago)$"
                     r"|^The post .{5,300} appeared first on .{2,60}$", re.I)


def fetch_image(src, zf):
    if zf is not None and not src.startswith("http"):
        name = next((n for n in zf.namelist() if n.endswith(src.lstrip("./"))), None)
        return zf.read(name) if name else None
    if urlsplit(src).scheme not in ("http", "https"):
        return None
    r = requests.get(src, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.content if len(r.content) < 15_000_000 else None


def save_image(data, folder, stats):
    im = Image.open(io.BytesIO(data))
    if im.width < 300 or im.height < 150:
        return None
    im = im.convert("RGB")
    im.thumbnail((1300, 1000))
    name = f"img{stats['images']}.jpg"
    im.save(folder / name, quality=82)
    stats["images"] += 1
    return name


def article_html(a, folder, stats):
    zf, body = None, a.get("body")
    if a.get("zip"):
        zf = zipfile.ZipFile(io.BytesIO(a["zip"]))
        body = zf.read(next(n for n in zf.namelist() if n.endswith(".html"))).decode("utf-8", "replace")
    s = BeautifulSoup(body, "lxml")
    for t in s(["script", "style", "iframe", "form", "button", "svg", "video", "audio", "nav", "h1", "head"]):
        t.decompose()
    for c in s.find_all(string=lambda x: isinstance(x, Comment)):
        c.extract()
    left = IMAGES_PER_ARTICLE
    lead = ""
    if a.get("lead") and not (s.find("img") and s.find("img") in s.find_all(True)[:8]):
        try:
            n = save_image(fetch_image(a["lead"], None), folder, stats)
            if n:
                lead, left = f'<figure><img src="{n}"/></figure>', left - 1
        except Exception as e:
            stats["warn"].append(f"image skipped: {type(e).__name__}")
    for img in s.find_all("img"):
        name = None
        if left > 0 and img.get("src"):
            try:
                data = fetch_image(img["src"], zf)
                name = save_image(data, folder, stats) if data else None
            except Exception as e:
                stats["warn"].append(f"image skipped: {type(e).__name__}")
        if name:
            img.attrs = {"src": name}
            left -= 1
        else:
            fig = img.find_parent("figure")
            (fig or img).decompose()
    for t in s.find_all(True):
        if t.name not in KEEP:
            t.unwrap()
            continue
        href, src = t.get("href"), t.get("src")
        t.attrs = {}
        if t.name == "a":
            url = urljoin(a["link"], href or "")
            if url.startswith("http"):
                t["href"] = url
            else:
                t.unwrap()
        elif t.name == "img":
            t["src"] = src
    for t in s.find_all("h2"):
        t.name = "h3"
    for t in s.find_all(["p", "h3", "li"]):
        if CLUTTER.search(t.get_text(" ", strip=True)):
            t.decompose()
    for t in s.find_all(["p", "h2", "h3", "h4", "li", "figure", "blockquote", "a"]):
        if not t.get_text(strip=True) and not t.find("img"):
            t.decompose()
    for t in list(s.contents):
        if isinstance(t, str) and CLUTTER.search(t.strip()):
            t.extract()
    if a.get("cut"):
        n = 0
        for t in list(s.contents):
            if n >= OPENING_WORDS:
                t.extract()
            else:
                n += len((t if isinstance(t, str) else t.get_text(" ")).split())
        s.append(BeautifulSoup(f"<p><b>This is the opening of a long article "
                               f"({round(a['words'] / WPM)} min).</b> {link(a['rest'], 'Read the rest in Readeck')}</p>", "html.parser"))
    return lead + str(s)


# ---------- page ----------
CSS = f"""
body{{font-family:'Liberation Serif','{REGIONAL_FONT}',serif;font-size:12.5pt;line-height:1.42;color:#000}}
h1,h2,h3,h4,.meta,.kick,.toc{{font-family:'Liberation Sans','{REGIONAL_FONT}',sans-serif}}
""" + """
h1{font-size:25pt;margin:0 0 2pt;line-height:1.1} h2{font-size:16pt;margin:16pt 0 6pt;border-bottom:1.5pt solid #000;padding-bottom:3pt}
h2.art{font-size:21pt;line-height:1.18;border:0;margin:4pt 0 6pt} h3,h4{font-size:13.5pt;margin:12pt 0 4pt}
p{margin:0 0 8pt} a{color:#123f8c;text-decoration:none} .pb{page-break-before:always}
.meta{font-size:9.5pt;color:#333;margin:0 0 8pt} .kick{font-size:9.5pt;color:#8a1f11;font-weight:bold;margin:0}
.story{margin:0 0 11pt;page-break-inside:avoid} h2,h3,.keep{page-break-after:avoid} .story .t{font-family:'Liberation Sans',sans-serif;font-weight:bold;font-size:12.5pt;line-height:1.25;margin:0 0 2pt}
.story p{margin:0 0 2pt} .story .meta{margin:0} .toc p{margin:0 0 6pt;font-size:11.5pt} .also{font-size:10.5pt}
.rg .t,.rg p{line-height:1.5} .brief p{margin:0 0 6pt;font-size:11.5pt;line-height:1.3}
figure{margin:8pt 0;page-break-inside:avoid;text-align:center} img{max-width:100%;max-height:105mm}
figcaption{font-size:9pt;color:#333;text-align:left;margin-top:3pt} blockquote{margin:8pt 0 8pt 10pt;padding-left:8pt;border-left:2pt solid #888}
pre,code{font-size:9.5pt;white-space:pre-wrap;word-wrap:break-word} table{font-size:9.5pt;border-collapse:collapse} td,th{border:.5pt solid #888;padding:2pt 4pt}
.line{border-bottom:.6pt solid #999;height:9.4mm}
"""
esc = html.escape


def link(url, text):
    return f'<a href="{esc(url, True)}">{esc(text)}</a>'


def short(t, n):
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= n:
        return t
    cut = t[:n]
    stop = max(cut.rfind(x) for x in (". ", "। ", "? ", "! "))
    return cut[:stop + 1] if stop > n * .45 else cut.rsplit(" ", 1)[0] + " …"


def clock(ts):
    return time.strftime("%a %H:%M", time.localtime(ts))


def attention(saved):
    """Saved articles Readeck could not get the text of."""
    return ["Saved, but Readeck got no text: " + link(r["url"], r["title"] or r["url"])
            for r in saved if not r["word_count"] and not r["is_archived"]][:8]


def build_page(day, items, saved, full, waiting, folder, stats):
    top = pick_top(items)
    shown = {o["link"] for e in top for o in [e] + e["related"][:2]} | {a["link"] for a in full}
    h = [f"<h1>{day:%A}</h1><p class='meta'>{day.day} {day:%B %Y} · {len(items)} new items in your feeds</p>"]
    att = attention(saved)
    if att:
        h.append("<h2>Needs your attention</h2><ul>" + "".join(f"<li>{x}</li>" for x in att) + "</ul>")
    h.append("<h2 id='contents'>In this issue</h2><div class='toc'>")
    for i, a in enumerate(full):
        mins = "opening only" if a.get("cut") else f"{max(1, round(a['words'] / WPM))} min"
        why = " · " + a["why"] if a["why"] else ""
        h.append(f"<p><a href='#a{i}'>{esc(a['title'])}</a><br/><span class='meta'>{esc(a['source'])} · {mins}{why}</span></p>")
    if waiting:
        h.append(f"<p class='meta'>{len(waiting)} more saved article{'s' if len(waiting) > 1 else ''} waiting: "
                 + ", ".join(link(a["rest"], short(a["title"], 50)) for a in waiting[:4]) + "</p>")
    h.append("</div><div class='pb'></div><h2>Top stories</h2>")
    for e in top:
        also = "".join(f"<br/>+ {link(o['link'], short(o['title'], 80))}" for o in e["related"][:2])
        h.append(f"<div class='story'><p class='t'>{link(e['link'], e['title'])}</p><p>{esc(short(e['text'], 280))}</p>"
                 f"<p class='meta'>{esc(e['feed'].split(' - ')[0])} · {clock(e['date'])}{'<span class=also>' + also + '</span>' if also else ''}</p></div>")
    brief = tech_brief(items, shown)
    if brief:
        h.append("<h2>Tech in brief</h2><div class='brief'>" + "".join(
            f"<p>{link(e['link'], e['title'])} <span class='meta'>{esc(e['feed'].split(' - ')[0].split(':')[0])}</span></p>" for e in brief) + "</div>")
    rg = regional(items)
    if rg:
        h.append(f"<h2>{esc(REGIONAL_HEADING)}</h2><div class='rg'>")
        for e in rg:
            h.append(f"<div class='story'><p class='t'>{link(e['link'], e['title'])}</p><p>{esc(short(e['text'], 220))}</p>"
                     f"<p class='meta'>{esc(e['feed'])} · {clock(e['date'])}</p></div>")
        h.append("</div>")
    for i, a in enumerate(full):
        try:
            body = article_html(a, folder, stats)
        except Exception as e:
            stats["warn"].append(f"article failed: {a['title'][:50]}: {type(e).__name__}")
            a["failed"] = True
            body = "<p>This article could not be laid out. Use the link above.</p>"
        by = f"{esc(a['author'])} · " if a["author"] else ""
        h.append(f"<div class='pb'></div><p class='kick'>{esc(a['source'])}</p><h2 class='art' id='a{i}'>{esc(a['title'])}</h2>"
                 f"<p class='meta'>{by}{a['words']} words · {link(a['link'], 'open original')} · <a href='#contents'>contents</a></p>{body}"
                 f"<p class='meta'><a href='#contents'>Back to contents</a></p>")
    for _ in range(NOTE_PAGES):
        h.append("<div class='pb'></div><p class='meta'>Notes</p>" + "<div class='line'></div>" * 20)
    stats.update(waiting=len(waiting), minutes=round(sum(OPENING_WORDS if a.get("cut") else a["words"] for a in full) / WPM),
                 top=len(top), brief=len(brief), regional=len(rg), full=len(full))
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'/><title>The Morning Brief {day}</title><style>{CSS}</style></head>"
            f"<body>{''.join(h)}</body></html>")


def make_pdf(src, dst, title):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox")
    m = lambda x: str(round(x * max(.6, PAGE_MM[0] / 179.7)))           # margins shrink with the page, not below 60 %
    foot = '<div style="font-size:8pt;color:#444;width:100%;text-align:right">_PAGENUM_ / _TOTAL_PAGES_</div>'
    subprocess.run(["nice", "-n", "10", "ebook-convert", str(src), str(dst), "--title", title, "--authors", "Morning Brief",
                    "--custom-size", f"{PAGE_MM[0]}x{PAGE_MM[1]}", "--unit", "millimeter", "--pdf-page-margin-left", m(34),
                    "--pdf-page-margin-right", m(34), "--pdf-page-margin-top", m(34), "--pdf-page-margin-bottom", m(40),
                    "--pdf-footer-template", foot, "--chapter", "/", "--chapter-mark", "none",
                    "--page-breaks-before", "/", "--disable-font-rescaling", "--margin-left", "0", "--margin-right", "0",
                    "--margin-top", "0", "--margin-bottom", "0"],
                   check=True, capture_output=True, env=env, timeout=600)


def mark_read(articles):
    """Saved articles printed in full become "read" in Readeck. Not those with only their opening here, nor failed ones."""
    try:
        import readeck_read
        return readeck_read.mark([a["key"] for a in articles if a.get("rest") and not a.get("cut") and not a.get("failed")])
    except Exception as e:
        return 0, f"Readeck: not marked as read ({type(e).__name__})"


def remember(day, keys):
    """Articles used today are not printed again for 30 days."""
    state = load_state()
    limit = (day - dt.timedelta(days=30)).isoformat()
    used = {k: v for k, v in state["used"].items() if v >= limit}
    used.update({k: day.isoformat() for k in keys})
    STATE.with_suffix(".tmp").write_text(json.dumps({"used": used}, indent=1))
    STATE.with_suffix(".tmp").replace(STATE)


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"used": {}}


def publish(pdf):
    """Copies the PDF to PUBLISH_DIR (never over an existing file) and runs SEND_COMMAND. Returns warnings."""
    warns = []
    if PUBLISH_DIR:
        dst = Path(PUBLISH_DIR).expanduser() / pdf.name
        if dst.exists():
            warns.append(f"already in {dst.parent}, not overwritten")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pdf, dst.with_name(dst.name + ".part"))
            dst.with_name(dst.name + ".part").replace(dst)
    if SEND_COMMAND:
        cmd = [str(pdf) if x == "{pdf}" else x for x in SEND_COMMAND]
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=300)
            if r.returncode:
                warns.append(f"send failed (exit {r.returncode}): {r.stderr.decode(errors='replace').strip()[:200]}")
        except (OSError, subprocess.TimeoutExpired) as e:
            warns.append(f"send failed: {type(e).__name__}")
    return warns


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()
    t0, day = time.time(), dt.date.today()
    state = load_state()
    stats = {"images": 0, "warn": []}
    week = feed_items(24 * 4)
    items = [e for e in week if e["date"] > time.time() - 26 * 3600]
    try:
        saved = saved_articles(SAVED_DAYS)
    except Exception as e:
        saved = []
        stats["warn"].append(f"Readeck not readable: {type(e).__name__}")
    full, waiting = pick_full(week, saved, state["used"])
    if not items and not full:
        sys.exit("nothing new: no PDF made")
    OUT.mkdir(exist_ok=True)
    pdf = OUT / f"Morning Brief {day}.pdf"
    with tempfile.TemporaryDirectory(prefix="daily-") as d:
        d = Path(d)
        (d / "daily.html").write_text(build_page(day, items, saved, full, waiting, d, stats), encoding="utf-8")
        make_pdf(d / "daily.html", d / "daily.pdf", f"The Morning Brief {day}")
        shutil.move(d / "daily.pdf", pdf)
    if args.publish:
        remember(day, [a["key"] for a in full])
        stats["marked read"], msg = mark_read(full)
        stats["warn"] += ([msg] if msg else []) + publish(pdf)
    print(f"{pdf.name}: {pdf.stat().st_size / 1e6:.1f} MB in {time.time() - t0:.0f} s, {stats}")


if __name__ == "__main__":
    main()
