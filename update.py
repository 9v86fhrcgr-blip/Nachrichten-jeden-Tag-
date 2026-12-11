import html
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = "https://9v86fhrcgr-blip.github.io/Nachrichten-jeden-Tag-/"
ECO = "https://www.tagesschau.de/wirtschaft/index~rss2.xml"
ALL = "https://www.tagesschau.de/index~rss2.xml"

TAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]

TEMPLATE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="Die 10 wichtigsten Nachrichten des Tages aus Politik und Wirtschaft, täglich aktualisiert.">
<meta name="robots" content="index, follow">
<link rel="canonical" href="%%BASE%%">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="Top 10 – Die wichtigsten Nachrichten des Tages">
<meta property="og:description" content="Politik und Wirtschaft kompakt: die 10 wichtigsten Meldungen des Tages.">
<meta property="og:url" content="%%BASE%%">
<title>Top 10 – Die wichtigsten Nachrichten des Tages</title>
<style>
:root{--bg:#f4f5fb;--card:#fff;--tx:#14142b;--mu:#62627a;--bd:#e3e4f1;--sh:0 6px 22px rgba(40,40,100,.10);box-sizing:border-box}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0e0e1a;--card:#1a1a2e;--tx:#f0f0fa;--mu:#a3a3bd;--bd:#2a2a44;--sh:0 6px 22px rgba(0,0,0,.4);color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0e0e1a;--card:#1a1a2e;--tx:#f0f0fa;--mu:#a3a3bd;--bd:#2a2a44;--sh:0 6px 22px rgba(0,0,0,.4);color-scheme:dark}
*{box-sizing:border-box}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.hd{background:linear-gradient(135deg,#5b2bff 0%,#ff3d8b 55%,#ff9a3d 100%);color:#fff;padding:calc(28px + env(safe-area-inset-top,0px)) 16px 56px}
.w{max-width:960px;margin:0 auto}
.hd h1{margin:0 0 6px;font-size:clamp(30px,6vw,46px);line-height:1.05;font-weight:850;letter-spacing:-1px}
.date{opacity:.92;font-size:15px}
main{max-width:960px;margin:-34px auto 0;padding:0 16px calc(40px + env(safe-area-inset-bottom,0px))}
.grid{display:grid;grid-template-columns:1fr;gap:14px}
@media (min-width:700px){.grid{grid-template-columns:1fr 1fr}.hero{grid-column:1/-1}}
.c{position:relative;background:var(--card);border:1px solid var(--bd);border-radius:20px;padding:20px 18px 16px;box-shadow:var(--sh);overflow:hidden;display:flex;flex-direction:column}
.c::before{content:"";position:absolute;left:0;top:0;right:0;height:6px;background:var(--g)}
.c.pol{--g:linear-gradient(90deg,#5b2bff,#ff3d8b);--a:#6a3dff}
.c.eco{--g:linear-gradient(90deg,#00b894,#00cec9);--a:#00957a}
.top{display:flex;align-items:center;gap:10px;margin-bottom:10px}
.num{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:var(--g);color:#fff;font-weight:800;font-size:18px}
.tag{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.7px;color:var(--a)}
.c h2{margin:0 0 8px;font-size:19px;line-height:1.25;font-weight:750}
.c p{margin:0 0 14px;color:var(--mu);font-size:15px}
.btn{margin-top:auto;align-self:flex-start;background:var(--g);color:#fff;text-decoration:none;font-weight:650;font-size:14px;padding:9px 16px;border-radius:999px}
.src{margin-top:10px;font-size:12px;color:var(--mu)}
.hero{padding:26px 22px 20px;background:var(--card)}
.hero h2{font-size:clamp(23px,4.4vw,32px);line-height:1.15;letter-spacing:-.4px}
.hero p{font-size:17px}
.hero .num{width:48px;height:48px;font-size:24px;border-radius:15px}
footer{margin-top:22px;font-size:12px;line-height:1.5;color:var(--mu)}
</style>
</head>
<body>
<header class="hd"><div class="w">
<h1>Top 10 des Tages</h1>
<div class="date">%%DATE%% · Politik &amp; Wirtschaft</div>
</div></header>
<main>
<div class="grid">
%%ITEMS%%
</div>
<footer>Automatisch aktualisiert am %%DATE%%. Schlagzeilen stammen aus den RSS-Feeds von tagesschau.de und gehören den jeweiligen Rechteinhabern. Mit „KI-Zusammenfassung“ markierte Texte werden automatisch von einer KI erstellt und können Fehler enthalten. Über „Weiterlesen“ gelangst du zum Originalartikel.</footer>
</main>
</body>
</html>
"""


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                      "(KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "de-DE,de;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        desc = html.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or ""))
        desc = re.sub(r"\s+", " ", desc).strip()
        if len(desc) > 220:
            desc = desc[:220].rsplit(" ", 1)[0] + "…"
        if title and link:
            out.append({"title": title, "link": link, "desc": desc})
    return out


PROMPT = (
    "Fasse den folgenden Nachrichtenartikel in 2 bis 3 sachlichen Sätzen auf Deutsch zusammen. "
    "Nenne die wichtigsten Fakten (wer, was, wann, wo, wichtige Zahlen). "
    "Formuliere komplett in eigenen Worten, ohne wörtliche Zitate und ohne Bewertung. "
    "Gib nur die Zusammenfassung aus.\n\nTitel: %s\n\nArtikel:\n%s"
)


def article_text(url):
    raw = fetch(url).decode("utf-8", "ignore")
    raw = re.sub(r"(?is)<(script|style|noscript|nav|footer|header|aside)[^>]*>.*?</\1>", " ", raw)
    out = []
    for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", raw):
        t = html.unescape(re.sub(r"<[^>]+>", " ", p))
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) > 60:
            out.append(t)
    return " ".join(out)[:6000]


def call_gemini(prompt, key):
    model = os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 800},
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


def add_summaries(items):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        print("Kein API-Schlüssel gefunden, es werden die Kurztexte verwendet.")
        return
    for cat, x in items:
        try:
            text = article_text(x["link"])
        except Exception as e:
            print("Artikelseite nicht lesbar (Kurztext bleibt):", x["link"], e)
            continue
        if len(text) < 300:
            print("Artikeltext zu kurz (Kurztext bleibt):", x["link"])
            continue
        try:
            summary = re.sub(r"\s+", " ", call_gemini(PROMPT % (x["title"], text), key)).strip()
            if 40 < len(summary) < 900:
                x["desc"] = summary
                x["ai"] = True
            else:
                print("Antwort der KI unbrauchbar (Kurztext bleibt):", x["link"])
        except Exception as e:
            print("KI-Anfrage fehlgeschlagen:", x["link"], e)
        time.sleep(7)


def pick(eco, general):
    seen = set()
    eco_items = []
    for x in eco:
        if x["link"] not in seen:
            seen.add(x["link"])
            eco_items.append(x)
    pol_items = []
    for x in general:
        if x["link"] not in seen:
            seen.add(x["link"])
            pol_items.append(x)
    pol, wi = pol_items[:6], eco_items[:4]
    rest = pol_items[6:] + eco_items[4:]
    while len(pol) + len(wi) < 10 and rest:
        pol.append(rest.pop(0))
    return [("pol", x) for x in pol] + [("eco", x) for x in wi]


def render(items, date_str):
    parts = []
    for i, (cat, x) in enumerate(items, 1):
        label = "Wirtschaft" if cat == "eco" else "Politik &amp; Welt"
        desc = "<p>%s</p>" % html.escape(x["desc"]) if x["desc"] else ""
        hero = " hero" if i == 1 else ""
        parts.append(
            '<article class="c %s%s"><div class="top"><span class="num">%d</span>'
            '<span class="tag">%s</span></div><h2>%s</h2>%s'
            '<a class="btn" href="%s" rel="noopener">Weiterlesen →</a>'
            '<div class="src">Quelle: tagesschau.de%s</div></article>'
            % (cat, hero, i, label, html.escape(x["title"]), desc, html.escape(x["link"], quote=True),
               " · KI-Zusammenfassung" if x.get("ai") else "")
        )
    page = TEMPLATE.replace("%%BASE%%", BASE).replace("%%DATE%%", date_str)
    return page.replace("%%ITEMS%%", "\n".join(parts))


def main():
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    date_str = "%s, %d. %s %d" % (TAGE[now.weekday()], now.day, MONATE[now.month - 1], now.year)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and now.hour != 7:
        print("Nicht 7 Uhr in Deutschland, Lauf wird übersprungen.")
        return
    try:
        eco = parse(fetch(ECO))
        general = parse(fetch(ALL))
    except Exception as e:
        print("Feed-Fehler:", e)
        sys.exit(1)
    items = pick(eco, general)
    if len(items) < 5:
        print("Zu wenige Meldungen, Seite bleibt unverändert.")
        sys.exit(1)
    add_summaries(items)
    open("index.html", "w", encoding="utf-8").write(render(items, date_str))
    open("sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n"
        "    <changefreq>daily</changefreq>\n  </url>\n</urlset>\n"
        % (BASE, now.strftime("%Y-%m-%d"))
    )
    print("Fertig:", len(items), "Meldungen")


if __name__ == "__main__":
    main()
