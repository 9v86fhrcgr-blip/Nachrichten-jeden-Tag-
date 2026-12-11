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
<footer>Automatisch aktualisiert am %%DATE%%. Schlagzeilen und Kurztexte stammen aus den RSS-Feeds von tagesschau.de und gehören den jeweiligen Rechteinhabern. Über „Weiterlesen“ gelangst du zum Originalartikel.</footer>
</main>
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
        hero = " hero" if i == 1 else ""
        parts.append(
            '<article class="c %s%s"><div class="top"><span class="num">%d</span>'
            '<span class="tag">%s</span></div><h2>%s</h2>%s'
            '<a class="btn" href="%s" rel="noopener">Weiterlesen →</a>'
            '<div class="src">Quelle: tagesschau.de</div></article>'
            % (cat, hero, i, label, html.escape(x["title"]), desc, html.escape(x["link"], quote=True))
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
