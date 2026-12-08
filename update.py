import html
import re
import sys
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
:root{--bg:#f6f5f1;--card:#fff;--tx:#1b1b1f;--mu:#6a6a72;--ac:#b3261e;--eco:#0b6b4f;--bd:#e4e2da;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#121214;--card:#1c1c20;--tx:#ececf0;--mu:#9b9ba5;--ac:#ff6b60;--eco:#4cc9a0;--bd:#2c2c33;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#121214;--card:#1c1c20;--tx:#ececf0;--mu:#9b9ba5;--ac:#ff6b60;--eco:#4cc9a0;--bd:#2c2c33;color-scheme:dark}
*{box-sizing:border-box}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.5 Georgia,"Times New Roman",serif}
.w{max-width:720px;margin:0 auto;padding:20px 16px 40px}
h1{font:800 28px/1.1 system-ui,-apple-system,"Segoe UI",sans-serif;margin:0 0 4px;letter-spacing:-.5px}
.date{color:var(--mu);font:14px system-ui,sans-serif;margin-bottom:16px}
.n{display:flex;gap:12px;background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:14px;margin-bottom:10px}
.k{font:800 22px system-ui,sans-serif;color:var(--mu);min-width:28px}
.tag{font:700 11px system-ui,sans-serif;text-transform:uppercase;letter-spacing:.6px;color:var(--ac)}
.n.eco .tag{color:var(--eco)}
.n h2{font:700 17px/1.3 system-ui,sans-serif;margin:2px 0 6px}
.n p{margin:0 0 6px;font-size:15px}
.src{font:12px system-ui,sans-serif;color:var(--mu)}
.src a{color:var(--mu)}
footer{margin-top:20px;font:12px/1.5 system-ui,sans-serif;color:var(--mu)}
</style>
</head>
<body>
<div class="w">
<h1>Top 10 des Tages</h1>
<div class="date">%%DATE%% · Politik &amp; Wirtschaft</div>
%%ITEMS%%
<footer>Automatisch aktualisiert am %%DATE%%. Schlagzeilen und Kurztexte stammen aus den RSS-Feeds von tagesschau.de und gehören den jeweiligen Rechteinhabern. Über „Weiterlesen“ gelangst du zum Originalartikel.</footer>
</div>
</body>
</html>
"""


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (news-top10)"})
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
        parts.append(
            '<div class="n %s"><div class="k">%d</div><div><div class="tag">%s</div>'
            '<h2>%s</h2>%s<div class="src">Quelle: tagesschau.de · '
            '<a href="%s" rel="noopener">Weiterlesen</a></div></div></div>'
            % (cat, i, label, html.escape(x["title"]), desc, html.escape(x["link"], quote=True))
        )
    page = TEMPLATE.replace("%%BASE%%", BASE).replace("%%DATE%%", date_str)
    return page.replace("%%ITEMS%%", "\n".join(parts))


def main():
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    date_str = "%s, %d. %s %d" % (TAGE[now.weekday()], now.day, MONATE[now.month - 1], now.year)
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
