import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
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
:root{--bg:#f3f8f4;--card:#fff;--tx:#12261b;--mu:#5b7566;--bd:#dce9e0;--chip:#e3eee6;--hv:#ebf4ed;--up:#1a7a52;--dn:#7a8f82;box-sizing:border-box}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0b1410;--card:#111d17;--tx:#e4f1e8;--mu:#8ca898;--bd:#1d3026;--chip:#16261e;--hv:#14231b;--up:#5fd29a;--dn:#9bb0a3;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0b1410;--card:#111d17;--tx:#e4f1e8;--mu:#8ca898;--bd:#1d3026;--chip:#16261e;--hv:#14231b;--up:#5fd29a;--dn:#9bb0a3;color-scheme:dark}
*{box-sizing:border-box}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.w,main{max-width:760px;margin:0 auto;padding-left:20px;padding-right:20px}
.hd{background:linear-gradient(135deg,#0d3b2b 0%,#1b6b4a 60%,#2f9a6a 100%);color:#fff;padding-top:calc(44px + env(safe-area-inset-top,0px));padding-bottom:34px}
.date{font-size:12.5px;letter-spacing:.09em;text-transform:uppercase;color:rgba(255,255,255,.72);font-weight:600;margin-bottom:10px}
h1{margin:0 0 8px;font-size:clamp(32px,6.5vw,46px);line-height:1.05;font-weight:700;letter-spacing:-.03em}
.sub{margin:0;color:rgba(255,255,255,.84);font-size:16px}
main{padding-bottom:calc(48px + env(safe-area-inset-bottom,0px))}
.bar{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:12px 0;background:color-mix(in srgb,var(--bg) 84%,transparent);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px)}
.tabs{flex:1 0 100%;display:flex;gap:2px;padding:3px;background:var(--chip);border-radius:12px;overflow-x:auto;max-width:100%;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.bar button{border:0;background:transparent;color:var(--mu);font:inherit;font-size:13.5px;font-weight:600;padding:7px 12px;border-radius:9px;cursor:pointer;white-space:nowrap}
.tabs button.on{background:#1f7a55;color:#fff}
.bar input{flex:1 1 160px;min-width:0;border:0;background:var(--chip);color:var(--tx);font:inherit;font-size:14.5px;padding:10px 14px;border-radius:12px;outline:none}
.bar input:focus{box-shadow:0 0 0 2px rgba(47,154,106,.45)}
#all{padding:8px 4px;font-size:13px}
#all:hover{color:var(--tx)}
.grid{display:block}
.c{--a:#7a7f8c;padding:18px 6px 16px;border-top:1px solid var(--bd);cursor:pointer;transition:background .15s}
.c:hover{background:var(--hv)}
.c:focus-visible{outline:2px solid var(--bd);outline-offset:-2px}
.c.hide{display:none}
.c.open{background:var(--hv);box-shadow:inset 3px 0 0 var(--a)}
.c.s-ts{--a:#14694a}
.c.s-sz{--a:#2f9e6b}
.c.s-welt{--a:#5cbf8a}
.c.s-faz{--a:#3f6b57}
.c.s-zeit{--a:#9ad0a8}
.c.s-hb{--a:#0f8a6b}
.top{display:flex;align-items:center;gap:8px;margin-bottom:6px}
.tag{display:inline-flex;align-items:center;gap:7px;font-size:12px;font-weight:650;letter-spacing:.06em;text-transform:uppercase;color:var(--mu)}
.dot{width:7px;height:7px;border-radius:50%;background:var(--a)}
.chev{margin-left:auto;color:var(--mu);font-size:14px;transition:transform .25s}
.c.open .chev{transform:rotate(180deg)}
.c h2{margin:0;font-size:clamp(18px,3.2vw,21px);line-height:1.3;font-weight:650;letter-spacing:-.01em}
.c .tx{margin:8px 0 0;color:var(--mu);font-size:15.5px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.c.open .tx{display:block;-webkit-line-clamp:unset;overflow:visible}
.more{display:grid;grid-template-rows:0fr;transition:grid-template-rows .28s ease}
.c.open .more{grid-template-rows:1fr}
.mi{overflow:hidden;min-height:0}
.mi-in{padding-top:12px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.btn{color:var(--tx);text-decoration:none;font-weight:650;font-size:14.5px;border-bottom:1.5px solid var(--a)}
.src{font-size:12.5px;color:var(--mu)}
.empty{padding:30px;text-align:center;color:var(--mu)}
footer{margin-top:28px;padding-top:18px;border-top:1px solid var(--bd);font-size:12.5px;line-height:1.6;color:var(--mu)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:10px;margin:18px 0 6px}
.tile{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:12px 14px}
.tl{font-size:11.5px;font-weight:650;letter-spacing:.07em;text-transform:uppercase;color:var(--mu)}
.tv{margin-top:4px;font-size:20px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.tc{margin-top:2px;font-size:13px;font-weight:650;font-variant-numeric:tabular-nums}
.tc.up{color:var(--up)}
.tc.dn{color:var(--dn)}
.ts{margin-top:2px;font-size:11.5px;color:var(--mu)}
.tcap{font-size:11.5px;color:var(--mu);margin:2px 0 4px}
@media (prefers-reduced-motion:reduce){.more,.chev,.c{transition:none}}
</style>
</head>
<body>
<header class="hd"><div class="w">
<div class="date">%%DATE%%</div>
<h1>Nachrichten des Tages</h1>
<p class="sub">Die wichtigsten Meldungen aus %%NSRC%% Quellen, kompakt und täglich neu.</p>
</div></header>
<main>
%%TILES%%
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
document.addEventListener("keydown",function(e){
  if(e.key==="/"&&document.activeElement!==q){e.preventDefault();q.focus();}
  if(e.key==="Escape"&&document.activeElement===q){q.value="";q.blur();apply();}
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


MARKETS = [
    ("DAX", "y", "^GDAXI", 0, ""),
    ("S&P 500", "y", "^GSPC", 0, ""),
    ("EUR/USD", "y", "EURUSD=X", 4, ""),
    ("Gold", "y", "GC=F", 0, " $"),
    ("Brent-Öl", "y", "BZ=F", 2, " $"),
    ("Bitcoin", "cg", "bitcoin", 0, " €"),
]


def num(n, dec, suffix=""):
    t = "{:,.{d}f}".format(n, d=dec)
    t = t.replace(",", "§").replace(".", ",").replace("§", ".")
    return t + suffix


def yahoo_quote(symbol):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=5d&interval=1d"
           % urllib.parse.quote(symbol))
    res = json.loads(fetch(url))["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    off = res["meta"].get("gmtoffset", 0)
    rows = [(t, o, c) for t, o, c in zip(res["timestamp"], q["open"], q["close"]) if c is not None]
    if len(rows) < 2:
        raise ValueError("zu wenig Daten")
    t1, o1, c1 = rows[-1]
    day = datetime.fromtimestamp(t1 + off, tz=timezone.utc).date()
    return {"price": c1, "prev": rows[-2][2], "open": o1, "day": day}


def coingecko_quote(coin):
    url = ("https://api.coingecko.com/api/v3/simple/price?ids=%s&vs_currencies=eur"
           "&include_24hr_change=true" % coin)
    d = json.loads(fetch(url))[coin]
    price = d["eur"]
    return {"price": price, "prev": price / (1 + d["eur_24h_change"] / 100.0), "open": None, "day": None}


def tile_html(label, q, dec, suffix, today):
    ch = (q["price"] / q["prev"] - 1) * 100
    cls, arrow = ("up", "▲") if ch >= 0 else ("dn", "▼")
    if q["day"] is None:
        sub = "letzte 24 Std."
    elif q["day"] == today and q["open"]:
        sub = "Eröffnung " + num(q["open"], dec, suffix)
    elif q["day"] == today:
        sub = "heute"
    else:
        sub = "Schluss %02d.%02d." % (q["day"].day, q["day"].month)
    return ('<div class="tile"><div class="tl">%s</div><div class="tv">%s</div>'
            '<div class="tc %s">%s %s %%</div><div class="ts">%s</div></div>'
            % (html.escape(label), num(q["price"], dec, suffix), cls, arrow,
               num(abs(ch), 2), html.escape(sub)))


def market_tiles(now):
    tiles = []
    for label, kind, sym, dec, suffix in MARKETS:
        try:
            q = yahoo_quote(sym) if kind == "y" else coingecko_quote(sym)
            tiles.append(tile_html(label, q, dec, suffix, now.date()))
        except Exception as e:
            print("Kachel nicht verfügbar (%s): %s" % (label, e))
    print("Märkte: %d von %d Kacheln" % (len(tiles), len(MARKETS)))
    if not tiles:
        return ""
    return ('<div class="tiles" role="list" aria-label="Märkte im Überblick">%s</div>'
            '<div class="tcap">Kurse zeitverzögert · Stand %s Uhr · Quellen: Yahoo Finance, CoinGecko</div>'
            % ("".join(tiles), now.strftime("%H:%M")))


def render(items, date_str, tiles_html=""):
    parts = []
    names = []
    for x in items:
        if (x["key"], x["name"]) not in names:
            names.append((x["key"], x["name"]))
    for x in items:
        desc = '<p class="tx">%s</p>' % html.escape(x["desc"]) if x["desc"] else ""
        parts.append(
            '<article class="c s-%s" data-cat="%s"><div class="top"><span class="tag"><i class="dot"></i>%s</span>'
            '<span class="chev" aria-hidden="true">▾</span></div>'
            '<h2>%s</h2>%s<div class="more"><div class="mi"><div class="mi-in">'
            '<a class="btn" href="%s" rel="noopener">Weiterlesen →</a>'
            '<span class="src">Quelle: %s%s</span></div></div></div></article>'
            % (x["key"], x["key"], html.escape(x["name"]), html.escape(x["title"]), desc,
               html.escape(x["link"], quote=True), html.escape(x["name"]),
               " · KI-Zusammenfassung" if x.get("ai") else "")
        )
    tabs = "\n".join('<button data-f="%s">%s</button>' % (k, html.escape(n)) for k, n in names)
    page = TEMPLATE.replace("%%BASE%%", BASE).replace("%%DATE%%", date_str)
    page = page.replace("%%NSRC%%", str(len(names))).replace("%%TABS%%", tabs)
    page = page.replace("%%TILES%%", tiles_html)
    return page.replace("%%ITEMS%%", "\n".join(parts))


def main():
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    date_str = "%s, %d. %s %d" % (TAGE[now.weekday()], now.day, MONATE[now.month - 1], now.year)
    mode = "markets" if os.environ.get("MODE") == "markets" else "news"
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        if now.hour == 7:
            mode = "news"
        elif now.hour == 9:
            mode = "markets"
        else:
            print("Weder 7 noch 9 Uhr in Deutschland, Lauf wird übersprungen.")
            return
    items = None
    if mode == "markets":
        try:
            items = json.load(open("news.json", encoding="utf-8"))
        except Exception as e:
            print("news.json fehlt, es werden die Nachrichten neu geholt:", e)
            mode = "news"
    if mode == "news":
        items = interleave(collect())
        if len(items) < 5:
            print("Zu wenige Meldungen, Seite bleibt unverändert.")
            sys.exit(1)
        add_summaries(items)
        json.dump(items, open("news.json", "w", encoding="utf-8"), ensure_ascii=False)
    tiles = market_tiles(now)
    open("index.html", "w", encoding="utf-8").write(render(items, date_str, tiles))
    open("sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n"
        "    <changefreq>daily</changefreq>\n  </url>\n</urlset>\n"
        % (BASE, now.strftime("%Y-%m-%d"))
    )
    print("Fertig (%s):" % mode, len(items), "Meldungen")


if __name__ == "__main__":
    main()
