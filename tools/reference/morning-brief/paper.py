#!/usr/bin/env python3
"""The daily PDF as a newspaper ("The Morning Brief"): front page, more news, full articles, a page for notes.

  paper.py             writes out/Morning Brief <date>.pdf and changes nothing else
  paper.py --publish   the real edition: also remembers the articles used, marks saved articles printed in full
                       as read in Readeck, and hands the PDF on (PUBLISH_DIR, SEND_COMMAND in settings.py)
Stories come from daily.py's collectors and rules. Weather: open-meteo.com, gets only the coordinates in settings.py.
Reading progress: a temporary copy of Kavita's database.
Chromium (PyQt6) makes the pages: first the articles, then the front with the right page numbers; pypdf joins them.
"""
import argparse, datetime as dt, html, os, re, shutil, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
import requests
import daily as D
from settings import (CITY, LAT, LON, TIMEZONE, WEATHER_HOURS, KAVITA_CONTAINER, KAVITA_USER, BOOKS, BOOK_DAYS, PAGE_MM,
                      TEXT_SCALE, FRONT_STORIES, REGIONAL_HEADING, REGIONAL_FONT)

# The layout's reference page is 179.7 x 239.6 mm. Box widths follow the page width (KW), box heights the page
# height (KH), type follows TEXT_SCALE. Below 130 mm (6 to 8 inch readers) some parts are stacked or left out.
W, H = PAGE_MM
KW, KH = W / 179.7, H / 239.6
NARROW = W < 130
COLS = 1 if NARROW else 2
AREA = W * H / (179.7 * 239.6) / TEXT_SCALE ** 2                  # how much text a page holds, 1 = the reference page
FRONT = FRONT_STORIES if FRONT_STORIES is not None else max(0, min(3, round(2 * AREA)))
FOOT_MM = max(58 * KH, min(58 * TEXT_SCALE, (.4 if NARROW else .33) * H))   # the footer's text keeps its size

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
esc = html.escape
warn = []


# ---------- weather ----------
SUN = ('<circle cx="12" cy="12" r="5" fill="#a86f00"/><g stroke="#a86f00" stroke-width="1.8" stroke-linecap="round">'
       + "".join(f'<line x1="12" y1="1.5" x2="12" y2="4" transform="rotate({a} 12 12)"/>' for a in range(0, 360, 45)) + "</g>")
MOON = '<path d="M19 14.5A8 8 0 1 1 10 4a6.5 6.5 0 0 0 9 10.5z" fill="#33507a"/>'
CLOUD = '<path d="M6 18a4 4 0 0 1 0-8 6 6 0 0 1 11.5-1A4.5 4.5 0 0 1 17.5 18z" fill="{f}" stroke="#222" stroke-width="1.4"/>'
PALE, GREY = CLOUD.replace("{f}", "#fff"), CLOUD.replace("{f}", "#bbb")
small = lambda x: f'<g transform="translate(9 -1) scale(.6)">{x}</g>'
up = lambda x: f'<g transform="translate(1 -3) scale(.92)">{x}</g>'
drops = lambda c, n: f'<g stroke="{c}" stroke-width="1.8" stroke-linecap="round">' + "".join(
    f'<line x1="{x}" y1="18" x2="{x - 1.5}" y2="22"/>' for x in (8, 12, 16)[:n]) + "</g>"
FOG = '<g stroke="#222" stroke-width="1.6" stroke-linecap="round"><line x1="3" y1="13" x2="21" y2="13"/><line x1="5" y1="17" x2="19" y2="17"/><line x1="3" y1="21" x2="16" y2="21"/></g>'


def sky(code, night):
    star = MOON if night else SUN
    if code == 0: return star, "Clear" if night else "Sunny"
    if code in (1, 2): return small(star) + PALE, "Mostly clear" if code == 1 else "Partly cloudy"
    if code == 3: return GREY, "Cloudy"
    if code in (45, 48): return small(star) + FOG, "Fog"
    if code in (51, 53, 55, 56, 57): return up(PALE) + drops("#1d5fa8", 2), "Drizzle"
    if code in (61, 63, 66, 80, 81): return up(GREY) + drops("#1d5fa8", 3), "Rain" if code != 61 else "Light rain"
    if code in (65, 67, 82): return up(GREY) + drops("#1d5fa8", 3), "Heavy rain"
    if 71 <= code <= 86: return up(GREY) + drops("#888", 3), "Snow"
    return up(GREY) + '<path d="M12 14l-3 5h3l-1.5 4 4.5-6h-3l1.5-3z" fill="#c78a00"/>', "Thunderstorm"


def moon_angle(when):
    """0 new, 90 first quarter, 180 full, 270 last quarter. Meeus' short formula, good to a few hours."""
    from math import cos, radians, sin
    T = (when.timestamp() / 86400 + 2440587.5 - 2451545) / 36525
    d, m, n = (radians(x % 360) for x in (297.8501921 + 445267.1114034 * T, 357.5291092 + 35999.0502909 * T, 134.9633964 + 477198.8675055 * T))
    e = (d * 57.29577951 + 6.289 * sin(n) - 2.1 * sin(m) + 1.274 * sin(2 * d - n) + .658 * sin(2 * d) + .214 * sin(2 * n) + .11 * sin(d)) % 360
    return e


def moon(day):
    """(drawing, name, percent lit) for the evening; a main phase is named on the day it happens."""
    from math import cos, radians
    at = lambda h: moon_angle(dt.datetime.combine(day, dt.time(0)) + dt.timedelta(hours=h))
    a, e, b = at(0), at(21), at(24)
    names = ("New moon", "Waxing crescent", "First quarter", "Waxing gibbous", "Full moon", "Waning gibbous", "Last quarter", "Waning crescent")
    name = names[int(b // 90) * 2] if int(a // 90) != int(b // 90) else names[int(e // 90) * 2 + 1]
    x = e if e <= 180 else 360 - e
    path = f'<path d="M12 4a8 8 0 0 1 0 16a{abs(cos(radians(x))) * 8:.2f} 8 0 0 {0 if x < 90 else 1} 0 -16z" fill="#f3d98b"/>'
    flip = "" if e <= 180 else ' transform="matrix(-1 0 0 1 24 0)"'
    return f'<circle cx="12" cy="12" r="8" fill="#444"/><g{flip}>{path}</g><circle cx="12" cy="12" r="8" fill="none" stroke="#222"/>', name, round((1 - cos(radians(e))) * 50)


def level(x, steps):
    return next(word for top, word in steps if x < top)


UV = ((3, "low"), (6, "moderate"), (8, "high"), (11, "very high"), (999, "extreme"))
AQI = ((51, "good"), (101, "moderate"), (151, "poor for sensitive people"), (201, "unhealthy"), (301, "very unhealthy"), (9999, "hazardous"))
hour = lambda h: f"{h % 12 or 12} {'am' if h < 12 else 'pm'}"


def advice(h, uv, aqi):
    """One line from the forecast itself, most serious first. Not an official warning."""
    code, feel, day = h["weather_code"], h["apparent_temperature"], range(5, 24)
    first = lambda codes: next((i for i in day if code[i] in codes), None)
    out = []
    if (i := first((95, 96, 99))) is not None: out.append(f"Thunderstorm likely from {hour(i)}")
    if (i := first((65, 67, 82))) is not None: out.append(f"Heavy rain from {hour(i)}")
    elif not out and (i := first((61, 63, 66, 80, 81))) is not None: out.append(f"Rain from {hour(i)}, take an umbrella")
    if aqi and aqi > 200: out.append("Very bad air, stay indoors if you can")
    if max(feel[5:]) >= 40: out.append(f"Dangerous heat, feels like {round(max(feel[5:]))}°")
    if (i := first((45, 48))) is not None:
        end = next((k for k in range(i, 24) if code[k] not in (45, 48)), 23)
        out.append(f"Fog until about {hour(end)}" if i <= 7 else f"Fog from {hour(i)}")
    if aqi and 150 < aqi <= 200: out.append("Unhealthy air, wear a mask outdoors")
    if min(feel[5:]) <= 8: out.append(f"Cold, feels like {round(min(feel[5:]))}°")
    if uv >= 8: out.append("Very strong sun around noon")
    if aqi and 100 < aqi <= 150: out.append("Air is poor for sensitive people")
    return ". ".join(out[:2]) + "." if out else "Nothing to watch out for today."


def get(url, **params):
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=20, params=dict(latitude=LAT, longitude=LON, timezone=TIMEZONE, forecast_days=1, **params))
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(5)


def weather(day):
    """(four entries, ear text, facts, advisory); without a forecast (None, text, moon only, "")."""
    pic, phase, lit = moon(day)
    svg = lambda x: f'<svg width="15" height="15" viewBox="0 0 24 24">{x}</svg>'
    fact = lambda k, v, icon="": f"<div data-drop>{svg(icon) if icon else ''}<span>{k}</span> <b>{v}</b></div>"
    moonfact = f'<div class="m" data-drop>{svg(pic)}<b>{phase}</b> <span>{lit}% lit</span></div>'
    try:
        j = get("https://api.open-meteo.com/v1/forecast", hourly="temperature_2m,apparent_temperature,weather_code,precipitation_probability",
                daily="temperature_2m_max,temperature_2m_min,sunrise,sunset,uv_index_max")
        h, d, out = j["hourly"], j["daily"], []
        assert h["time"][0].startswith(str(day))
        for i, name in WEATHER_HOURS:
            icon, word = sky(h["weather_code"][i], i < 6 or i >= 18)
            out.append((name, round(h["temperature_2m"][i]), word, icon, h["precipitation_probability"][i] or 0))
        clock = lambda s: dt.datetime.fromisoformat(s).strftime("%-I:%M")
        ear = (f"High {round(d['temperature_2m_max'][0])}°, low {round(d['temperature_2m_min'][0])}°<br>"
               f"feels up to {round(max(h['apparent_temperature'][5:]))}°<br>rain chance {max(x or 0 for x in h['precipitation_probability'][5:])}%")
        uv, aqi = d["uv_index_max"][0], None
        try:
            v = [x for x in get("https://air-quality-api.open-meteo.com/v1/air-quality", hourly="us_aqi")["hourly"]["us_aqi"][6:22] if x is not None]
            aqi = round(sum(v) / len(v))
        except Exception as e:
            warn.append(f"air quality: {type(e).__name__}")
        facts = ('<div class="facts">' + fact("Sunrise", clock(d["sunrise"][0]) + " am") + fact("Sunset", clock(d["sunset"][0]) + " pm")
                 + f'<div class="m" data-drop><span>UV index</span> <b>{round(uv)}</b> <span>{level(round(uv), UV)}</span></div>'
                 + (f'<div class="m" data-drop><span>AQI (US)</span> <b>{aqi}</b> <span>{level(aqi, AQI)}</span></div>' if aqi is not None else "") + moonfact + "</div>")
        return out, ear, facts, advice(h, uv, aqi)
    except Exception as e:
        warn.append(f"weather: {type(e).__name__}")
        return None, "Forecast not<br>available", f'<div class="facts">{moonfact}</div>', ""


# ---------- Kavita ----------
def books():
    try:
        with tempfile.TemporaryDirectory(prefix="kavita-") as d:
            for x in ("kavita.db", "kavita.db-wal"):
                subprocess.run(["docker", "cp", "-q", f"{KAVITA_CONTAINER}:/kavita/config/{x}", d], capture_output=True)
            c = sqlite3.connect(f"{d}/kavita.db")
            since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=BOOK_DAYS)).strftime("%Y-%m-%d")
            rows = c.execute("""select s.Name, c.Range, c.TitleName, p.PagesRead, c.Pages from AppUserProgresses p
                join Series s on s.Id=p.SeriesId join Chapter c on c.Id=p.ChapterId join AspNetUsers u on u.Id=p.AppUserId
                where u.UserName=? and p.PagesRead>0 and p.PagesRead<c.Pages and p.LastModifiedUtc>=? order by p.LastModifiedUtc desc limit ?""",
                             (KAVITA_USER, since, BOOKS)).fetchall()
            c.close()
        out = []
        for name, rng, title, read, pages in rows:
            if title and title.startswith(name):
                name = title
            elif rng and re.fullmatch(r"[\d.]{1,6}", rng) and rng != "0":
                name += f" {rng}"
            out.append((name, read, pages))
        return out
    except Exception as e:
        warn.append(f"Kavita: {type(e).__name__}")
        return []


# ---------- small pieces ----------
def source(e):
    return re.sub(r"^Latest from ", "", (e.get("feed") or "").split(" - ")[0]).replace(" > ", " ").split(":")[0]


def summary(e, n):
    """Hacker News entries hold only addresses and counts: nothing to print."""
    return "" if re.match(r"Article URL:|https?://\S+$", e["text"]) else D.short(e["text"], n)


def story(e, n, cls="", pic=None, drop=False, move=""):
    img = f'<img src="{pic}">' if pic else ""
    also = "".join(f'<br>+ {D.link(o["link"], D.short(o["title"], 80))}' for o in e.get("related", [])[:2]) if cls == "more" else ""
    return (f'<article class="{cls}"{" data-drop" if drop else ""}{f' data-move="{move}"' if move else ""}>{img}<h3>{D.link(e["link"], e["title"])}</h3><p data-trim>{esc(summary(e, n))}</p>'
            f'<small>{esc(source(e))}{" · " + D.clock(e["date"]) if cls == "more" else ""}{also}</small></article>')


def soften(parts):
    """Hyphenation points for justified English columns, from calibre."""
    mark = "\n<!--part-->\n"
    code = ("import sys,re\nfrom calibre.utils.hyphenation.hyphenate import add_soft_hyphens as a,dictionary_for_locale as d\nk=d('en')\n"
            "t=open(sys.argv[-1],encoding='utf-8').read()\n"
            "open(sys.argv[-1],'w',encoding='utf-8').write(re.sub(r'(?<![<&/\\w])[a-z]{6,}(?![^<]*>)',lambda m,a=a,k=k:a(m[0],k),t))")
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8") as f:
        f.write(mark.join(parts))
        f.flush()
        r = subprocess.run(["calibre-debug", "-c", code, "--", f.name], capture_output=True, timeout=60)
        out = Path(f.name).read_text(encoding="utf-8").split(mark)
    if r.returncode or len(out) != len(parts):
        warn.append("no hyphenation")
        return parts
    return out


def clean(body):
    """Drop a site's leftover date and photo-credit lines."""
    s = D.BeautifulSoup(body, "lxml")
    for p in s.find_all("p"):
        x = p.get_text(" ", strip=True)
        if len(x) < 90 and not p.find("img") and re.match(r"(Image|Photo|Photograph|Credit|Illustration)( by|:)|[A-Z][a-z]{2,8} \d{1,2}, 20\d\d(,| at|$)", x) or re.fullmatch(r"\d+ Comments?", x):
            p.decompose()
    return s.body.decode_contents() if s.body else body


# ---------- styles ----------
CSS = "".join(f"@font-face{{font-family:'{a}';src:url('file://{FONTS}/{f}');font-weight:{w};font-style:{s}}}" for a, f, w, s in (
    ("Fraktur", "frak.ttf", "400 900", "normal"), ("Play", "play.ttf", "400 900", "normal"), ("Play", "playi.ttf", "400 900", "italic"),
    ("SSerif", "ss.ttf", "200 900", "normal"), ("SSerif", "ssi.ttf", "200 900", "italic"), ("Frank", "frank.ttf", "100 900", "normal"))) + """
*{box-sizing:border-box}body{margin:0;color:#000;font:450 10.4pt/1.34 SSerif,'__RFONT__',serif}a{color:inherit;text-decoration:none}h1,h2,h3,h4,p{margin:0}
small,.w span,.w i,.bk span{font:8pt/1.25 Frank,'__RFONT__',sans-serif;color:#333}img{width:100%;display:block;object-fit:cover}
.page{width:__W__mm;height:__H__mm;padding:9mm 10mm 8mm 11mm;overflow:hidden;break-after:page;display:flex;flex-direction:column}.page:last-child{break-after:auto}
h3{font:750 13.5pt/1.1 Play,'__RFONT__';margin-bottom:3pt}h4{font:700 9pt Frank;letter-spacing:.08em;text-transform:uppercase;text-align:center;margin-bottom:4pt}
h4.b{font:700 11.5pt/1.3 '__RFONT__';letter-spacing:0}.rg p{font:600 9pt/1.42 '__RFONT__';margin-bottom:3.5pt}
.top{display:grid;grid-template-columns:29mm 1fr 29mm;align-items:center;gap:3mm}.ear{border:.8pt solid #000;padding:3pt 1pt;font:7.6pt/1.3 Frank;text-align:center}
.mast{font:35ptw/1 Fraktur;text-align:center;white-space:nowrap}.rule{border-top:2.4pt solid #000;border-bottom:.7pt solid #000;height:4.4pt;margin-top:4pt}
.dl{display:flex;justify-content:space-between;font:italic 9pt Play;padding:2.5pt 0;border-bottom:.7pt solid #000;margin-bottom:6pt}
.front{display:grid;grid-template-columns:1fr 53mm;grid-template-rows:minmax(0,1fr);flex:1;min-height:0}.L{padding-right:8pt;border-right:.6pt solid #000;overflow:hidden;min-height:0}.R{padding-left:8pt;overflow:hidden;min-height:0}
.lead{border-bottom:.6pt solid #000;padding-bottom:5pt}.lead img{height:43mmh;object-position:50% 12%;margin-bottom:5pt}.lead h3{text-align:center;margin-bottom:4pt}
.pair{display:grid;grid-template-columns:repeat(__PAIR__,1fr);padding-top:5pt}.pair article{padding-right:7pt}.pair article:only-child{grid-column:1/-1;padding:0}.pair article+article{border-left:.6pt solid #000;padding:0 0 0 7pt}.pair h3{font-size:12pt}.pair p{font-size:9.6pt}
.R section{border-bottom:.6pt solid #000;padding-bottom:6pt;margin-bottom:6pt}.R section:last-child{border:0;margin:0;padding:0}ul{margin:0;padding-left:10pt;font-size:9.2pt;line-height:1.3}
.bad{border:1.4pt solid #a3180f!important;padding:4pt 5pt!important}.bad h4,.bad b{color:#a3180f}
.adv{font:650 8.6pt/1.25 Frank;text-align:center;margin-top:4pt;border-top:.4pt solid #999;padding-top:4pt}.wx{display:flex}.facts{display:grid;grid-template-columns:1fr 1fr;gap:1.5pt 4pt;margin-top:4pt;border-top:.4pt solid #999;padding-top:4pt;font:8pt/1.3 Frank}.facts .m{grid-column:1/3}.facts svg{vertical-align:-3pt;margin-right:3pt}.facts span{color:#333}.w{text-align:center;flex:1}.w svg{display:block;margin:0 auto 1pt}.w b{display:block;font-size:13pt;line-height:1.1}.w span,.w i{display:block;font-style:normal;font-size:7.6pt}.w i.r{color:#1d5fa8}
.bk{margin-bottom:3pt}.bk b{font-size:9.4pt;line-height:1.2;display:block}.bar{height:5pt;border:.8pt solid #000;margin:2pt 0 1pt}.bar div{height:100%;background:#444}
.foot{border-top:2.4pt solid #000;margin-top:6pt;padding-top:1.5pt}.foot>div{border-top:.7pt solid #000;padding-top:6pt;display:grid;grid-template-columns:1fr 1fr 1fr;height:__FOOT__mm}
.foot section{padding:0 7pt;border-left:.6pt solid #000;overflow:hidden;min-height:0}.foot section:first-child{padding-left:0;border:0}.foot section:last-child{padding-right:0}
.in,.br{font-size:9pt;line-height:1.25;margin-bottom:3.5pt}.in b{font-weight:650}.foot .in{font-size:8.8pt;margin-bottom:3pt}
.hd{display:flex;justify-content:space-between;font:italic 9pt Play;border-bottom:.7pt solid #000;padding-bottom:3pt;margin-bottom:8pt}
.two{flex:1;min-height:0;columns:__COLS__;column-gap:16pt;column-rule:.6pt solid #000;column-fill:auto;overflow:hidden}.two article,.two .g{break-inside:avoid;margin-bottom:8pt}.two h2{font:700 9.5pt Frank;letter-spacing:.08em;text-transform:uppercase;border-top:2pt solid #000;padding-top:3pt;margin-bottom:5pt;break-after:avoid}
.two h2.b{font:700 13pt/1.4 '__RFONT__';letter-spacing:0}.two .rg h3{font:700 11pt/1.4 '__RFONT__';margin-bottom:1pt}.two .rg p{font-weight:450;font-size:9.6pt}.two p{font-size:9.8pt}
.line{border-bottom:.6pt solid #999;height:9.6mmf}
.ttl{font:750 26pt/1.08 Play,'__RFONT__';text-align:center;margin-bottom:5pt}.by{text-align:center;font:italic 10pt Play;margin-bottom:8pt}
.cols{columns:__COLS__;column-gap:16pt;column-rule:.6pt solid #000;font-size:11pt;line-height:1.38;text-align:justify;orphans:2;widows:2}.cols p{text-indent:1em}.cols h3{margin:8pt 0 3pt;text-align:left;break-after:avoid}
.cols figure{margin:0 0 6pt;break-inside:avoid}.cols img{max-height:75mmh}.cols figcaption{font:8pt/1.3 Frank;color:#333;text-align:left}.cols blockquote{margin:5pt 0 5pt 8pt;padding-left:7pt;border-left:1.5pt solid #000;font-style:italic}.cols blockquote p{text-indent:0}
.cols pre,.cols code{font-size:8.6pt;white-space:pre-wrap;overflow-wrap:anywhere;text-align:left}.cols table{font-size:8.6pt;border-collapse:collapse;text-align:left}.cols td,.cols th{border:.5pt solid #888;padding:2pt}.cols ul,.cols ol{padding-left:14pt;margin:4pt 0;font-size:inherit}.cols a{text-decoration:underline;text-decoration-thickness:.4pt;text-underline-offset:1.5pt}
""" + ("""
.top{grid-template-columns:1fr}.ear,.dl .n{display:none}.pair{grid-template-columns:1fr}.pair article{padding:0 0 5pt}.pair article+article{border:0;border-top:.6pt solid #000;padding:5pt 0 0}
.front{grid-template-columns:1fr 39%}.in.one{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.wx{display:grid;grid-template-columns:1fr 1fr;gap:3pt 0}.foot section{padding:0 4pt}.ttl{font-size:18pt}
""" if NARROW else "")


def sized(css):
    """Lengths in the layout: "mm" follows the page width, "mmh" the page height, "mmf" stays as it is,
    "pt" follows TEXT_SCALE, "ptw" (the masthead) the page width."""
    num = lambda m, k: f"{float(m[1]) * k:.2f}".rstrip("0").rstrip(".")
    css = re.sub(r"(\d+(?:\.\d+)?)mmh\b", lambda m: num(m, KH) + "mm", css)
    css = re.sub(r"(\d+(?:\.\d+)?)mmf\b", lambda m: num(m, 1) + "mm", css)
    css = re.sub(r"(\d+(?:\.\d+)?)ptw\b", lambda m: num(m, KW) + "pt", css)
    css = re.sub(r"(\d+(?:\.\d+)?)mm\b", lambda m: num(m, KW) + "mm", css)
    return re.sub(r"(\d+(?:\.\d+)?)pt\b", lambda m: num(m, TEXT_SCALE) + "pt", css)


CSS = sized(CSS).replace("__COLS__", str(COLS)).replace("__FOOT__", f"{FOOT_MM:.1f}").replace("__PAIR__", str(1 if NARROW else max(1, FRONT))).replace("__W__", f"{W}").replace("__H__", f"{H - .2:.1f}").replace("__RFONT__", REGIONAL_FONT)
# Shortens texts word by word, then drops the last item, until every box fits its place.
FIT = """(()=>{let cut=0;const ov=b=>b.scrollHeight>b.clientHeight+1||b.scrollWidth>b.clientWidth+2;const bare=s=>![...s.children].some(c=>c.tagName!=='H4'&&c.textContent.trim());
for(const box of document.querySelectorAll('.fit')){let guard=4000;const gone=[];
while(guard-->0&&ov(box)){
 const len=p=>p.textContent.length*(p.closest('.lead')?.5:1);const ps=[...box.querySelectorAll('[data-trim]')].filter(p=>len(p)>70).sort((a,b)=>len(b)-len(a));cut++;
 if(ps.length){ps[0].textContent=ps[0].textContent.replace(/\\s*…$/,'').replace(/[\\s.,;:]*\\S+\\s*$/,'')+' …';continue}
 const im=box.querySelector('.lead img');if(im){const h=im.getBoundingClientRect().height;im.dataset.h0=im.dataset.h0||h;if(h>im.dataset.h0*.6){im.style.height=(h*.93)+'px';continue}}
 const d=[...box.querySelectorAll('[data-drop]')];if(d.length){const x=d.pop(),s=x.closest('section');gone.push([x,x.parentNode,x.nextSibling]);
  const to=x.dataset.move&&document.getElementById(x.dataset.move);if(to&&!box.contains(to))to.prepend(x);else x.remove();
  if(s&&box.contains(s)&&bare(s)){s.dataset.had=1;gone.push([s,s.parentNode,s.nextSibling]);s.remove()}continue}
 const l=box.querySelector('.lead h3');const s=l?parseFloat(getComputedStyle(l).fontSize):0;if(s>18){l.style.fontSize=(s-1)+'px';continue}
 const pic=box.querySelector('.lead img');if(pic){pic.remove();continue}
 const q=[...box.querySelectorAll('[data-trim]')].pop();if(q){if(q.textContent.length<30)q.remove();else q.textContent=q.textContent.replace(/\\s*…$/,'').replace(/[\\s.,;:]*\\S+\\s*$/,'')+' …';continue}break}
 for(let i=gone.length-1;i>=0;i--){const [x,p,n]=gone[i];if(!p.isConnected)continue;const was=[x.parentNode,x.nextSibling];
  p.insertBefore(x,n&&n.parentNode===p?n:null);if(ov(box)){if(was[0])was[0].insertBefore(x,was[1]);else x.remove()}}
 for(const s of box.querySelectorAll('section[data-had]'))if(bare(s))s.remove()}
const m=document.getElementById('more');if(m&&!m.children.length)m.parentNode.remove();
const over=[...document.querySelectorAll('.fit')].filter(ov).length;return cut+' '+over})()"""


def wrap(body):
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>'


class Printer:
    def __init__(self, folder):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--no-sandbox --disable-gpu")
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtWebEngineCore import QWebEnginePage
        self.folder, self.app, self.n = folder, QApplication(["paper"]), 0
        self.page = QWebEnginePage()

    def pdf(self, body, margins=(0, 0, 0, 0)):
        from PyQt6.QtCore import QEventLoop, QMarginsF, QSizeF, QTimer, QUrl
        from PyQt6.QtGui import QPageLayout, QPageSize
        self.n += 1
        src, dst = self.folder / f"p{self.n}.html", self.folder / f"p{self.n}.pdf"
        src.write_text(wrap(body), encoding="utf-8")
        loop, res = QEventLoop(), {}
        def stop(key):
            return lambda *a: (res.__setitem__(key, a), loop.quit())
        def wait(key, start):
            t = QTimer(); t.setSingleShot(True); t.timeout.connect(loop.quit); t.start(60000)
            start(); loop.exec(); t.stop()
            if key not in res:
                raise RuntimeError(f"page maker: no answer ({key})")
            return res[key]
        done = stop("load"); self.page.loadFinished.connect(done)
        ok = wait("load", lambda: self.page.load(QUrl.fromLocalFile(str(src))))[0]
        self.page.loadFinished.disconnect(done)
        if not ok:
            raise RuntimeError("page did not load")
        QTimer.singleShot(700, loop.quit); loop.exec()          # fonts
        fit = wait("fit", lambda: self.page.runJavaScript(FIT, stop("fit")))[0]
        lay = QPageLayout(QPageSize(QSizeF(*PAGE_MM), QPageSize.Unit.Millimeter), QPageLayout.Orientation.Portrait, QMarginsF(*margins), QPageLayout.Unit.Millimeter)
        done = stop("pdf"); self.page.pdfPrintingFinished.connect(done)
        ok = wait("pdf", lambda: self.page.printToPdf(str(dst), lay))[1]
        self.page.pdfPrintingFinished.disconnect(done)
        if not ok:
            raise RuntimeError("PDF not written")
        return dst, fit


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args()
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import Link
    from pypdf.generic import ArrayObject, Fit, NameObject
    t0, day = time.time(), dt.date.today()
    long = f"{day:%A}, {day.day} {day:%B %Y}"
    state = D.load_state()
    stats = {"images": 0, "warn": warn}
    week = D.feed_items(96)
    items = [e for e in week if e["date"] > time.time() - 26 * 3600]
    try:
        saved = D.saved_articles(D.SAVED_DAYS)
    except Exception as e:
        saved = []
        warn.append(f"Readeck: {type(e).__name__}")
    full, waiting = D.pick_full(week, saved, state["used"])
    top = D.pick_top(items)
    tech = D.tech_brief(items, {e["link"] for e in top})
    regional = D.regional(items)
    if not top:
        sys.exit("no top stories: no paper made")

    with tempfile.TemporaryDirectory(prefix="paper-") as d:
        d = Path(d)
        # lead photo: the first of the three best stories that has one
        pic = None
        for e in top[:3]:
            try:
                u = D.lead_image(e)
                n = D.save_image(D.fetch_image(u, None), d, stats) if u else None
                if n:
                    pic = n
                    top.remove(e); top.insert(0, e)
                    break
            except Exception as x:
                warn.append(f"lead photo: {type(x).__name__}")
        bodies = []
        for f in full:
            try:
                bodies.append(clean(D.article_html(f, d, stats)))
            except Exception as e:
                warn.append(f"article failed: {f['title'][:50]}: {type(e).__name__}")
                f["failed"] = True
                bodies.append("<p>This article could not be laid out. Tap the title to open it.</p>")
        bodies = soften(bodies) if bodies else []
        pr = Printer(d)
        parts, start = [], []
        page = 3
        for f, b in zip(full, bodies):
            by = " · ".join(esc(x) for x in (f["author"], f["source"]) if x)
            pdf, _ = pr.pdf(f'<div class="ttl">{D.link(f["link"], f["title"])}</div><div class="by">{by}</div><div class="cols">{b}</div>', tuple(x * KW for x in (11, 17, 10, 11)))
            start.append(page)
            page += len(PdfReader(pdf).pages)
            parts.append(pdf)
        total = page                                                     # the notes page is the last one

        wx, ear, facts, advisory = weather(day)
        att = D.attention(saved)
        need = ('<section><h4>Needs attention</h4><ul>' + "".join(f"<li data-drop>{x}</li>" for x in att[:4]) + "</ul></section>") if att else ""
        adv = f'<div class="adv">{esc(advisory)}</div>' if advisory else ""
        wxs = f"<section><h4>Weather · {CITY}</h4>" + ('<div class="wx">' + "".join(
            f'<div class="w"{" data-drop" if k >= 2 else ""}><svg width="22" height="22" viewBox="0 0 24 24">{i}</svg><b>{t}°</b><span>{h}</span><i>{w}</i>'
            + (f'<i class="r">rain {r}%</i>' if r >= 20 else "") + "</div>" for k, (h, t, w, i, r) in enumerate(wx)) + "</div>" if wx else "") + adv + facts + "</section>"
        rd = "".join(f'<div class="bk" data-drop><b>{esc(D.short(n, 60))}</b><div class="bar"><div style="width:{max(2, round(100 * p / q))}%"></div></div>'
                     f'<span>page {p} of {q} · {round(100 * p / q)}%</span></div>' for n, p, q in books())
        rds = f"<section><h4>On the nightstand</h4>{rd}</section>" if rd else ""
        rgs = ('<section class="rg"><h4 class="b">{esc(REGIONAL_HEADING)}</h4>' + "".join(f"<p data-drop>{D.link(e['link'], e['title'])}</p>" for e in regional[:3]) + "</section>") if regional else ""
        size = 25 if len(top[0]["title"]) < 55 else 21 if len(top[0]["title"]) < 85 else 18
        mins = round(sum(D.OPENING_WORDS if f.get("cut") else f["words"] for f in full) / D.WPM)
        if NARROW:                                                       # one line each: page, then title
            inside = "".join(f'<p class="in one"><small>{s}</small> <a href="http://page.invalid/{s}"><b>{esc(f["title"])}</b></a></p>' for f, s in zip(full, start))
        else:
            inside = "".join(f'<p class="in"><a href="http://page.invalid/{s}"><b>{esc(D.short(f["title"], 64))}</b></a> <small>{esc(f["source"])} · '
                             f'{"opening only" if f.get("cut") else str(max(1, round(f["words"] / D.WPM))) + " min"} · page {s}</small></p>' for f, s in zip(full, start))
        front = (f'<div class="page"><div class="top"><div class="ear"><b>TODAY</b><br>{ear}</div><div class="mast">The Morning Brief</div>'
                 f'<div class="ear"><b>INSIDE</b><br>{len(full)} article{"s" if len(full) != 1 else ""}<br>about {mins} minutes<br>notes on page {total}</div></div><div class="rule"></div>'
                 f'<div class="dl"><span>No. {day.timetuple().tm_yday}</span><span>{long}</span><span class="n">{len(items)} new items today</span></div>'
                 f'<div class="front"><div class="L fit"><style>.lead h3{{font-size:{size * TEXT_SCALE * max(.72, min(1, KW)):.1f}pt}}</style>{story(top[0], 420, "lead", pic)}<div class="pair">{"".join(story(e, 260, drop=True, move="more") for e in top[1:1 + FRONT])}</div></div>'
                 f'<div class="R fit">{wxs}{need}{rds}{rgs}</div></div>'
                 f'<div class="foot"><div style="grid-template-columns:1fr 1fr"><section class="fit"><h4>In this issue</h4>{inside or "<p class=in>No full articles today.</p>"}</section>'
                 f'<section class="fit"><h4>Tech in brief</h4>' + "".join(f'<p class="br" data-drop>{D.link(e["link"], e["title"])} <small>{esc(source(e))}</small></p>' for e in tech) + "</section></div></div></div>")
        more = "".join(story(e, 420, "more", drop=True) for e in top[1 + FRONT:])
        head = lambda n: f'<div class="hd"><span>{long}</span><span>The Morning Brief</span><span>{n}</span></div>'
        rgm = "".join(f'<article class="rg" data-drop><h3>{D.link(e["link"], e["title"])}</h3><p data-trim>{esc(D.short(e["text"], 260))}</p><small>{esc(source(e))}</small></article>' for e in regional)
        wait = "".join(f'<p class="in" data-drop>{D.link(x["rest"], D.short(x["title"], 90))}</p>' for x in waiting[:5])
        second = (f'<div class="page">{head(2)}<div class="two fit">' + f'<div><h2>More news</h2><div id="more">{more}</div></div>' + (f'<h2 class="b">{esc(REGIONAL_HEADING)}</h2>{rgm}' if rgm else "")
                  + (f'<div class="g"><h2>Saved, waiting for space ({len(waiting)})</h2>{wait}</div>' if wait else "") + "</div></div>")
        notes = f'<div class="page">{head(total)}<h4 style="text-align:left;margin:0">Notes</h4>' + '<div class="line"></div>' * max(5, int((H - 34) / 9.6)) + "</div>"
        f1, fit = pr.pdf(front + second)
        f2, _ = pr.pdf(notes)
        over, _ = pr.pdf("".join(f'<div class="page">{head(p)}</div>' for p in range(3, total))) if total > 3 else (None, 0)

        w = PdfWriter()
        for f in [f1, *parts, f2]:
            w.append(str(f), import_outline=False)
        assert len(w.pages) == total, f"{len(w.pages)} pages, expected {total}"
        if over:
            for i, p in enumerate(PdfReader(over).pages):
                w.pages[2 + i].merge_page(p)
        for ref in w.pages[0].get("/Annots", []):                        # "In this issue" jumps to the article
            an = ref.get_object()
            m = re.match(r"http://page\.invalid/(\d+)", str(an.get("/A", {}).get("/URI", "")))
            if m:
                del an["/A"]
                an[NameObject("/Dest")] = ArrayObject([w.pages[int(m[1]) - 1].indirect_reference, NameObject("/Fit")])
        pw, ph = float(w.pages[0].mediabox.width), float(w.pages[0].mediabox.height)
        for i in range(1, total):                                        # the name at the top leads back to the front page
            w.add_annotation(i, Link(rect=(pw * .37, ph - 42 * KW, pw * .63, ph - 18 * KW), target_page_index=0, fit=Fit.fit(), border=[0, 0, 0]))
        w.add_outline_item(title="Front page", page_number=0)
        for f, s in zip(full, start):
            w.add_outline_item(title=f["title"][:90], page_number=s - 1)
        w.add_outline_item(title="Notes", page_number=total - 1)
        w.add_metadata({"/Title": f"The Morning Brief {day}", "/Author": "Morning Brief"})
        w.compress_identical_objects()
        D.OUT.mkdir(exist_ok=True)
        out = D.OUT / f"Morning Brief {day}.pdf"
        w.write(str(d / "all.pdf"))
        shutil.move(d / "all.pdf", out)
    if a.publish:
        D.remember(day, [f["key"] for f in full])
        marked, msg = D.mark_read(full)
        warn.extend(([msg] if msg else []) + D.publish(out))
        print(f"marked as read in Readeck: {marked}")
    print(f"{out.name}: {total} pages, {out.stat().st_size / 1e6:.1f} MB in {time.time() - t0:.0f} s, "
          f"fit (cuts, still too long): {fit}, top {len(top)} tech {len(tech)} regional {len(regional)} full {len(full)} waiting {len(waiting)}, warnings {warn}")
    sys.stdout.flush()
    os._exit(0)                                                          # Chromium can hang on a normal exit


if __name__ == "__main__":
    main()
