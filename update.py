import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = "https://9v86fhrcgr-blip.github.io/Nachrichten-jeden-Tag-/"
PER_SOURCE = 5
MAX_AI = int(os.environ.get("MAX_AI") or 20)

# Sender: Kürzel, Anzeigename, Feeds (Adresse, Anzahl) in Anzeigereihenfolge
SOURCES = [
    ("ts", "Tagesschau", [("https://www.tagesschau.de/index~rss2.xml", 3),
                          ("https://www.tagesschau.de/wirtschaft/index~rss2.xml", 2)]),
    ("sz", "Süddeutsche", [("https://rss.sueddeutsche.de/rss/Topthemen", 5)]),
    ("welt", "Welt", [("https://www.welt.de/feeds/topnews.rss", 5)]),
    ("faz", "FAZ", [("https://www.faz.net/rss/aktuell/", 5)]),
    ("zeit", "Zeit", [("https://newsfeed.zeit.de/index", 5)]),
    ("hb", "Handelsblatt", [("https://www.handelsblatt.com/contentexport/feed/top-themen/", 5)]),
]

TAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]

TEMPLATE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="Die wichtigsten Nachrichten des Tages von Tagesschau, Süddeutsche, Welt, FAZ, Zeit und Handelsblatt, täglich aktualisiert.">
<meta name="robots" content="index, follow">
<link rel="canonical" href="%%BASE%%">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="Nachrichten des Tages – Politik und Wirtschaft">
<meta property="og:description" content="Die wichtigsten Meldungen von sechs Nachrichtenquellen kompakt an einem Ort.">
<meta property="og:url" content="%%BASE%%">
<title>Nachrichten des Tages – Politik und Wirtschaft</title>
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
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:14px}
.tabs{display:flex;gap:8px}
.bar button{border:1px solid var(--bd);background:var(--card);color:var(--tx);font:inherit;font-size:14px;font-weight:650;padding:9px 15px;border-radius:999px;cursor:pointer;box-shadow:var(--sh)}
.bar button.on{background:var(--tx);color:var(--bg);border-color:var(--tx)}
.bar input{flex:1 1 170px;min-width:0;border:1px solid var(--bd);background:var(--card);color:var(--tx);font:inherit;font-size:15px;padding:10px 16px;border-radius:999px;box-shadow:var(--sh)}
.c{cursor:pointer}
.c.hide{display:none}
.chev{margin-left:auto;color:var(--mu);transition:transform .2s}
.c.open .chev{transform:rotate(180deg)}
.c .tx{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.c.open .tx{display:block;-webkit-line-clamp:unset;overflow:visible}
.more{display:none}
.c.open .more{display:flex;flex-direction:column;align-items:flex-start}
.empty{padding:22px;text-align:center;color:var(--mu)}

.c.s-ts{--g:linear-gradient(90deg,#1e63ff,#5b2bff);--a:#3b6dff}
.c.s-sz{--g:linear-gradient(90deg,#ff3d5a,#ff8a3d);--a:#e0344f}
.c.s-welt{--g:linear-gradient(90deg,#00a3ff,#00d1b2);--a:#0088cc}
.c.s-faz{--g:linear-gradient(90deg,#444b66,#8a93b8);--a:#5a6388}
.c.s-zeit{--g:linear-gradient(90deg,#a259ff,#ff5fa8);--a:#a049e8}
.c.s-hb{--g:linear-gradient(90deg,#00b894,#00cec9);--a:#00957a}
.tabs{flex-wrap:wrap}
</style>
</head>
<body>
<header class="hd"><div class="w">
<h1>Nachrichten des Tages</h1>
<div class="date">%%DATE%% · %%NSRC%% Quellen</div>
</div></header>
<main>
<div class="bar">
<div class="tabs">
<button class="on" data-f="all">Alle</button>
%%TABS%%
</div>
<input type="search" id="q" placeholder="Suchen …" aria-label="Meldungen durchsuchen">
<button id="all">Alle aufklappen</button>
</div>
<div class="grid">
%%ITEMS%%
</div>
<div id="empty" class="empty" style="display:none">Keine passenden Meldungen gefunden.</div>
<footer>Automatisch aktualisiert am %%DATE%%. Schlagzeilen und Kurztexte stammen aus den RSS-Feeds der genannten Sender und gehören den jeweiligen Rechteinhabern. Mit „KI-Zusammenfassung“ markierte Texte werden automatisch von einer KI erstellt und können Fehler enthalten. Über „Weiterlesen“ gelangst du zum Originalartikel, einige Artikel sind kostenpflichtig.</footer>
</main>
<script>
(function(){
var cards=[].slice.call(document.querySelectorAll(".c"));
var q=document.getElementById("q"),all=document.getElementById("all"),empty=document.getElementById("empty");
var tabs=[].slice.call(document.querySelectorAll(".tabs button")),cat="all";
function sync(){
  var vis=cards.filter(function(c){return !c.classList.contains("hide")});
  var allOpen=vis.length>0&&vis.every(function(c){return c.classList.contains("open")});
  all.textContent=allOpen?"Alle zuklappen":"Alle aufklappen";
  cards.forEach(function(c){c.setAttribute("aria-expanded",c.classList.contains("open")?"true":"false")});
}
function apply(){
  var t=q.value.trim().toLowerCase(),n=0;
  cards.forEach(function(c){
    var ok=(cat==="all"||c.getAttribute("data-cat")===cat)&&(!t||c.textContent.toLowerCase().indexOf(t)>-1);
    c.classList.toggle("hide",!ok);
    if(ok)n++;
  });
  empty.style.display=n?"none":"block";
  sync();
}
tabs.forEach(function(b){b.addEventListener("click",function(){
  cat=b.getAttribute("data-f");
  tabs.forEach(function(x){x.classList.toggle("on",x===b)});
  apply();
})});
q.addEventListener("input",apply);
all.addEventListener("click",function(){
  var vis=cards.filter(function(c){return !c.classList.contains("hide")});
  var allOpen=vis.every(function(c){return c.classList.contains("open")});
  vis.forEach(function(c){c.classList.toggle("open",!allOpen)});
  sync();
});
cards.forEach(function(c){
  c.setAttribute("tabindex","0");
  c.addEventListener("click",function(e){
    if(e.target.closest("a"))return;
    c.classList.toggle("open");sync();
  });
  c.addEventListener("keydown",function(e){
    if((e.key==="Enter"||e.key===" ")&&e.target===c){e.preventDefault();c.classList.toggle("open");sync();}
  });
});
sync();
})();
</script>
</body>
</html>
"""

PROMPT = (
    "Fasse den folgenden Nachrichtenartikel in 2 bis 3 sachlichen Sätzen auf Deutsch zusammen. "
    "Nenne die wichtigsten Fakten (wer, was, wann, wo, wichtige Zahlen). "
    "Formuliere komplett in eigenen Worten, ohne wörtliche Zitate und ohne Bewertung. "
    "Gib nur die Zusammenfassung aus.\n\nTitel: %s\n\nArtikel:\n%s"
)


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                      "(KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "de-DE,de;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    out = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        desc = clean(it.findtext("description"))
        out.append((title, link, desc))
    for it in root.iter("{http://www.w3.org/2005/Atom}entry"):
        ns = "{http://www.w3.org/2005/Atom}"
        title = clean(it.findtext(ns + "title"))
        el = it.find(ns + "link")
        link = (el.get("href") if el is not None else "") or ""
        desc = clean(it.findtext(ns + "summary") or it.findtext(ns + "content"))
        out.append((title, link.strip(), desc))
    items = []
    for title, link, desc in out:
        if len(desc) > 220:
            desc = desc[:220].rsplit(" ", 1)[0] + "…"
        if title and link:
            items.append({"title": title, "link": link, "desc": desc})
    return items


def collect():
    result = []
    seen = set()
    for key, name, feeds in SOURCES:
        picked = []
        for url, count in feeds:
            try:
                entries = parse(fetch(url))
            except Exception as e:
                print("Feed nicht lesbar (%s): %s %s" % (name, url, e))
                continue
            n = 0
            for x in entries:
                if x["link"] in seen:
                    continue
                seen.add(x["link"])
                x.update({"key": key, "name": name})
                picked.append(x)
                n += 1
                if n >= count:
                    break
        picked = picked[:PER_SOURCE]
        print("%s: %d Meldungen" % (name, len(picked)))
        if picked:
            result.append(picked)
    return result


def interleave(groups):
    ranked = []
    for r in range(PER_SOURCE):
        for g in groups:
            if r < len(g):
                g[r]["rank"] = r + 1
                ranked.append(g[r])
    return ranked


def article_text(url):
    raw = fetch(url).decode("utf-8", "ignore")
    raw = re.sub(r"(?is)<(script|style|noscript|nav|footer|header|aside)[^>]*>.*?</\1>", " ", raw)
    out = []
    for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", raw):
        t = clean(p)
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
    calls = 0
    for x in items:
        if calls >= MAX_AI:
            print("Limit von %d KI-Anfragen erreicht, Rest bleibt beim Kurztext." % MAX_AI)
            break
        try:
            text = article_text(x["link"])
        except Exception as e:
            print("Artikelseite nicht lesbar (Kurztext bleibt):", x["link"], e)
            continue
        if len(text) < 500:
            print("Artikeltext zu kurz oder Bezahlschranke (Kurztext bleibt):", x["link"])
            continue
        calls += 1
        try:
            summary = re.sub(r"\s+", " ", call_gemini(PROMPT % (x["title"], text), key)).strip()
            if 40 < len(summary) < 900:
                x["desc"] = summary
                x["ai"] = True
            else:
                print("Antwort der KI unbrauchbar (Kurztext bleibt):", x["link"])
        except urllib.error.HTTPError as e:
            print("KI-Anfrage fehlgeschlagen:", x["link"], e)
            if e.code == 429:
                print("Tageslimit der KI erreicht, Rest bleibt beim Kurztext.")
                break
        except Exception as e:
            print("KI-Anfrage fehlgeschlagen:", x["link"], e)
        time.sleep(7)


def render(items, date_str):
    parts = []
    names = []
    for x in items:
        if (x["key"], x["name"]) not in names:
            names.append((x["key"], x["name"]))
    for x in items:
        desc = '<p class="tx">%s</p>' % html.escape(x["desc"]) if x["desc"] else ""
        parts.append(
            '<article class="c s-%s" data-cat="%s"><div class="top"><span class="num">%d</span>'
            '<span class="tag">%s</span><span class="chev" aria-hidden="true">▾</span></div>'
            '<h2>%s</h2>%s<div class="more"><a class="btn" href="%s" rel="noopener">Weiterlesen →</a>'
            '<div class="src">Quelle: %s%s</div></div></article>'
            % (x["key"], x["key"], x["rank"], html.escape(x["name"]), html.escape(x["title"]), desc,
               html.escape(x["link"], quote=True), html.escape(x["name"]),
               " · KI-Zusammenfassung" if x.get("ai") else "")
        )
    tabs = "\n".join('<button data-f="%s">%s</button>' % (k, html.escape(n)) for k, n in names)
    page = TEMPLATE.replace("%%BASE%%", BASE).replace("%%DATE%%", date_str)
    page = page.replace("%%NSRC%%", str(len(names))).replace("%%TABS%%", tabs)
    return page.replace("%%ITEMS%%", "\n".join(parts))


def main():
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    date_str = "%s, %d. %s %d" % (TAGE[now.weekday()], now.day, MONATE[now.month - 1], now.year)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and now.hour != 7:
        print("Nicht 7 Uhr in Deutschland, Lauf wird übersprungen.")
        return
    items = interleave(collect())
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
