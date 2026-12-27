#!/usr/bin/env python3
"""Erzeugt die App-Seiten unter apps/<slug>/ und die App-Liste auf der Startseite.

Quelle: werkzeuge/apps.json (von Hand gepflegt: Reihenfolge, Kategorie (cat, optional
weitere unter also, z. B. "also": ["sport"]), Kurztext,
Google-Play-Paket, Schul-Edition, Ordner der Rechtstexte unter rechtliches/ oder
Pfad der Datenschutzerklärung auf der Projektseite der App) plus die öffentlichen
Daten aus dem App Store (Beschreibung, Screenshots, Icon, Version, Preis).

Aufruf im Repo-Wurzelverzeichnis:
    python3 werkzeuge/app-seiten.py            # lädt alles neu aus dem App Store
    python3 werkzeuge/app-seiten.py --offline  # nutzt nur die gespeicherten Daten

Danach die Änderungen prüfen und committen.
"""
import hashlib
import html
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONF = os.path.join(ROOT, "werkzeuge", "apps.json")
SPELLING = os.path.join(ROOT, "werkzeuge", "schreibweisen.txt")
CACHE = os.path.join(ROOT, "werkzeuge", "appstore-daten.json")
ARTIST = 6811330539
SITE = "https://wisdompeak.de/"
# Rechtstexte (rechtliches/) und Projektseiten der Apps (z. B. Drawmory/) bleiben im Repo
# simaehlmann-cloud.github.io, weil App Store Connect und Universal Links darauf zeigen.
LEGACY = "https://simaehlmann-cloud.github.io/"
MAX_SHOTS = 5

CATS = {"lernen": "Lernen", "schule": "Für Lehrkräfte", "sport": "Sport & Verein", "freizeit": "Freizeit & Alltag"}
AS = "https://apps.apple.com/de/app/id{}"
GP = "https://play.google.com/store/apps/details?id={}"

e = html.escape


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "wisdompeak-site-builder"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def load_store(offline):
    if offline:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    raw = json.loads(fetch(f"https://itunes.apple.com/lookup?id={ARTIST}&entity=software&country=de&limit=200"))
    keep = ("trackId", "trackName", "description", "formattedPrice", "version", "minimumOsVersion",
            "languageCodesISO2A", "genres", "artworkUrl512", "screenshotUrls", "ipadScreenshotUrls",
            "currentVersionReleaseDate", "fileSizeBytes", "contentAdvisoryRating")
    data = {str(r["trackId"]): {k: r.get(k) for k in keep} for r in raw["results"] if r.get("wrapperType") == "software"}
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
    return data


def sized(url, spec):
    return re.sub(r"/[^/]+$", "/" + spec, url)


def download(url, path, offline):
    if offline and os.path.exists(path):
        return
    with open(path, "wb") as f:
        f.write(fetch(url))


def versioned(slug, name):
    """Dateiname mit Prüfsumme (icon.jpg?v=1a2b3c4d), damit Browser neue Bilder sofort laden."""
    with open(os.path.join(ROOT, "apps", slug, name), "rb") as f:
        return f"{name}?v={hashlib.md5(f.read()).hexdigest()[:8]}"


def load_spelling():
    """Schreibweisen für Zwischenüberschriften, Schlüssel in Großbuchstaben (ß wird SS)."""
    words = {}
    with open(SPELLING, encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if w and not w.startswith("#"):
                words[w.upper()] = w
    return words


SPELLING_WORDS = None
UNKNOWN_WORDS = set()


def heading_case(line):
    """GROSS geschriebene App-Store-Zwischenüberschrift in normale Schreibweise bringen."""
    global SPELLING_WORDS
    if SPELLING_WORDS is None:
        SPELLING_WORDS = load_spelling()

    def fix(m):
        w = m.group(0)
        if w.upper() in SPELLING_WORDS:
            return SPELLING_WORDS[w.upper()]
        UNKNOWN_WORDS.add(w)
        return w.lower()

    out = re.sub(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß'’/\-]*", fix, line)
    m = re.search(r"[A-Za-zÄÖÜäöüß]", out)
    return out[:m.start()] + out[m.start()].upper() + out[m.start() + 1:] if m else out


def desc_html(text):
    """App-Store-Beschreibung in Absätze, Listen und Zwischenüberschriften umwandeln."""
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        for l in lines:
            if re.match(r"^[•\-–\*✓✔]\s*", l):
                items.append(re.sub(r"^[•\-–\*✓✔]\s*", "", l))
                continue
            flush()
            letters = re.sub(r"[^A-Za-zÄÖÜäöüß]", "", l)
            if len(l) < 60 and letters and letters.upper() == letters and len(letters) > 2:
                out.append(f"<h3>{e(heading_case(l))}</h3>")
            else:
                out.append(f"<p>{e(l)}</p>")
        flush()
    return "\n".join(out)


HEAD = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Wisdompeak Apps">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimg}">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#1f2c4d">
<link rel="icon" href="{up}logo.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="stylesheet" href="{up}style.css?v=9">
{extra}
</head>
<body>
"""

NAV = """<header><div class="wrap">
  <a class="logo" href="{up}index.html"><img src="{up}logo.svg" alt="" width="42" height="42">Wisdompeak Apps</a>
  <button class="menu" id="menu" type="button" aria-expanded="false" aria-controls="nav" aria-label="Menü öffnen"><span></span><span></span><span></span></button>
  <nav id="nav"><a href="{up}index.html#apps">Meine Apps</a><a href="{up}index.html#schulen">Für Schulen</a><a href="{up}schueler/">Schülerbereich</a><a href="{up}index.html#youtube">YouTube</a><a href="{up}index.html#ueber-mich">Über mich</a><a href="{up}index.html#kontakt">Kontakt</a></nav>
</div></header>
"""

FOOT = """<footer><div class="wrap">
  <span>© 2026 Simon Mählmann · Wisdompeak Apps</span>
  <a href="{up}impressum.html">Impressum</a>
  <a href="{up}datenschutz.html">Datenschutz</a>
</div></footer>
<script src="{up}site.js?v=3"></script>
</body>
</html>
"""

APPLE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm0 3v13h10V5H7zm5 14.2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/></svg>'
PLAY_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3.5v17a1 1 0 0 0 1.5.86l14-8.5a1 1 0 0 0 0-1.72l-14-8.5A1 1 0 0 0 5 3.5z"/></svg>'


def app_page(a, s, shots, school=None):
    up = "../../"
    price = price_long(a, s)
    btns = [f'<a class="btn sun" href="{AS.format(a["id"])}">{APPLE_SVG}<span><small>Laden im</small><b>App Store</b></span></a>']
    if a.get("school"):
        btns[0] = btns[0].replace("<small>Laden im</small>", "<small>Normale Version im</small>")
        btns.append(f'<a class="btn" href="{AS.format(a["school"])}">{APPLE_SVG}<span><small>Schulversion im</small><b>App Store</b></span></a>')
    if a.get("play"):
        btns.append(f'<a class="btn" href="{GP.format(a["play"])}">{PLAY_SVG}<span><small>Jetzt bei</small><b>Google Play</b></span></a>')
    facts = [("Preis", price), ("Kategorie", CATS[a["cat"]]), ("Version", s.get("version") or ""),
             ("Voraussetzung", f'iOS / iPadOS {s.get("minimumOsVersion")} oder neuer')]
    if a.get("play"):
        facts.append(("Android", "bei Google Play"))
    links = []
    if a.get("legal"):
        links.append(f'<a href="{LEGACY}{a["legal"]}datenschutz.html">Datenschutzerklärung der App</a>')
        links.append(f'<a href="{LEGACY}{a["legal"]}impressum.html">Impressum der App</a>')
    if a.get("privacy"):
        links.append(f'<a href="{LEGACY}{e(a["privacy"])}">Datenschutzerklärung der App</a>')
    sp = (school or {}).get("formattedPrice") or ""
    schoolnote = (f'<p class="schoolnote">Die Schulversion ({e(sp)}) enthält alle Funktionen ohne In-App-Käufe und lässt sich über Apple School Manager auf Schul-iPads verteilen.</p>'
                  if a.get("school") else "")
    shot_html = "".join(
        f'<img src="{versioned(a["slug"], f)}" alt="Screenshot {i + 1} von {e(a["name"])}" loading="lazy" width="{w}" height="{h}">'
        for i, (f, w, h) in enumerate(shots))
    body = f"""<main>
<section class="apphero"><div class="wrap">
  <img class="appicon" src="{versioned(a["slug"], "icon.jpg")}" alt="" width="140" height="140">
  <div>
    <p class="crumb"><a href="{up}index.html#apps">Alle Apps</a> · {e(CATS[a["cat"]])}</p>
    <h1>{e(a["name"])}</h1>
    <p class="lead">{e(a["tagline"])}</p>
    <div class="btns">{"".join(btns)}</div>{schoolnote}
  </div>
</div></section>
<section class="shots-band" aria-label="Screenshots"><div class="wrap">
  <div class="shots" id="shots" tabindex="0">{shot_html}</div>
  <div class="shotnav"><button type="button" data-d="-1" aria-label="Vorheriger Screenshot">‹</button><button type="button" data-d="1" aria-label="Nächster Screenshot">›</button></div>
</div></section>
<section><div class="wrap appbody">
  <article class="desc"><h2>Über die App</h2>
{desc_html(s.get("description") or "")}
  </article>
  <aside class="facts">
    <h2>Auf einen Blick</h2>
    <dl>{"".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in facts if v)}</dl>
    {('<div class="factlinks">' + "".join(links) + "</div>") if links else ""}
  </aside>
</div></section>
</main>
"""
    desc = a["tagline"]
    extra = f'<link rel="canonical" href="{SITE}apps/{a["slug"]}/">\n' + jsonld(a, s)
    return (HEAD.format(title=e(f'{a["name"]} – Wisdompeak Apps'), desc=e(desc), up=up, ogimg=f'{SITE}apps/{a["slug"]}/icon.jpg', extra=extra)
            + NAV.format(up=up) + body + FOOT.format(up=up))


def price_short(a, s):
    p = s.get("formattedPrice") or ""
    return f"{p} + In-App-Kauf" if a.get("iap") else p


def price_long(a, s):
    p = s.get("formattedPrice") or ""
    return f"{p} zum Ausprobieren, Vollversion als einmaliger In-App-Kauf (kein Abo)" if a.get("iap") else p


def card(a, s, school=None):
    price = price_short(a, s)
    links = [f'<a href="apps/{a["slug"]}/">Details</a>']
    if a.get("school"):
        sp = (school or {}).get("formattedPrice") or ""
        links.append(f'<details class="pick"><summary class="sb as"><svg class="si" width="13" height="13" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm0 3v13h10V5H7zm5 14.2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/></svg>App Store</summary><div class="pickmenu">'
                     f'<a href="{AS.format(a["id"])}"><b>Normale Version</b><small>{"Gratis starten, Vollversion per In-App-Kauf" if a.get("iap") else e(price)}</small></a>'
                     f'<a href="{AS.format(a["school"])}"><b>Schulversion</b><small>{e(sp)} einmalig, alles enthalten, ohne In-App-Käufe, für Schul-iPads</small></a>'
                     f'</div></details>')
    else:
        links.append(f'<a class="sb as" href="{AS.format(a["id"])}"><svg class="si" width="13" height="13" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm0 3v13h10V5H7zm5 14.2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/></svg>App Store</a>')
    if a.get("play"):
        links.append(f'<a class="sb gp" href="{GP.format(a["play"])}"><svg class="si" width="13" height="13" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3.5v17a1 1 0 0 0 1.5.86l14-8.5a1 1 0 0 0 0-1.72l-14-8.5A1 1 0 0 0 5 3.5z"/></svg>Google Play</a>')
    cats = " ".join([a["cat"]] + a.get("also", []))
    return (f'<article class="app" data-cat="{cats}">'
            f'<a href="apps/{a["slug"]}/" tabindex="-1" aria-hidden="true"><img src="apps/{a["slug"]}/{versioned(a["slug"], "icon.jpg")}" alt="" loading="lazy" width="76" height="76"></a>'
            f'<div><h3><a class="plain" href="apps/{a["slug"]}/">{e(a["name"])}</a></h3>'
            f'<span class="tag">{e(CATS[a["cat"]])} · {e(price)}</span><p>{e(a["tagline"])}</p>'
            f'</div><div class="links">{"".join(links)}</div></article>')


def school_card(a, s, sch):
    disc = '<span class="disc">Bildungsrabatt ab 20 Lizenzen</span>' if a.get("edu_discount") else ""
    return (f'<article class="school"><img src="apps/{a["slug"]}/{versioned(a["slug"], "icon.jpg")}" alt="" loading="lazy" width="64" height="64">'
            f'<div><h3>{e(sch.get("trackName") or a["name"])}</h3>'
            f'<p class="price"><b>{e(sch.get("formattedPrice") or "")}</b> einmalig · alle Funktionen · keine In-App-Käufe</p>{disc}'
            f'<p>{e(a["tagline"])}</p>'
            f'<div class="links"><a class="sb as" href="{AS.format(a["school"])}"><svg class="si" width="13" height="13" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm0 3v13h10V5H7zm5 14.2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/></svg>App Store</a><a href="apps/{a["slug"]}/">Mehr zur App</a></div></div></article>')


def sitemap(apps):
    urls = [""] + [f"apps/{a['slug']}/" for a in apps]
    body = "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "</urlset>\n"


def jsonld(a, s):
    p = (s.get("formattedPrice") or "").replace("€", "").replace(",", ".").strip()
    offers = {"@type": "Offer", "price": "0" if p.lower() == "gratis" or not p else p, "priceCurrency": "EUR"}
    data = {"@context": "https://schema.org", "@type": "MobileApplication", "name": a["name"],
            "description": a["tagline"], "operatingSystem": f'iOS {s.get("minimumOsVersion")}, iPadOS',
            "applicationCategory": "EducationalApplication" if a["cat"] in ("lernen", "schule") else
            ("SportsApplication" if a["cat"] == "sport" else "GameApplication" if "Spiele" in (s.get("genres") or []) else "LifestyleApplication"),
            "image": f'{SITE}apps/{a["slug"]}/icon.jpg', "url": f'{SITE}apps/{a["slug"]}/',
            "installUrl": AS.format(a["id"]), "offers": offers,
            "author": {"@type": "Person", "name": "Simon Mählmann"},
            "publisher": {"@type": "Organization", "name": "Wisdompeak Apps", "url": SITE}}
    if s.get("version"):
        data["softwareVersion"] = s["version"]
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def replace_block(text, name, content):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pat.search(text):
        sys.exit(f"Marke {start} fehlt in index.html")
    return pat.sub(lambda _: start + "\n" + content + "\n" + end, text)


def main():
    offline = "--offline" in sys.argv
    with open(CONF, encoding="utf-8") as f:
        apps = json.load(f)
    store = load_store(offline)
    cards, wall, schools = [], [], []
    for a in apps:
        s = store.get(str(a["id"]))
        if not s:
            print("Nicht im App Store gefunden:", a["name"])
            continue
        d = os.path.join(ROOT, "apps", a["slug"])
        os.makedirs(d, exist_ok=True)
        download(sized(s["artworkUrl512"], "256x256bb.jpg"), os.path.join(d, "icon.jpg"), offline)
        urls = (s.get("screenshotUrls") or s.get("ipadScreenshotUrls") or [])[:MAX_SHOTS]
        shots = []
        for i, u in enumerate(urls):
            m = re.search(r"/(\d+)x(\d+)bb\.\w+$", u)
            w, h = (int(m.group(1)), int(m.group(2))) if m else (9, 16)
            tw = 360 if h >= w else 720
            th = round(h * tw / w)
            name = f"screen-{i + 1}.jpg"
            download(sized(u, f"{tw}x0w.jpg"), os.path.join(d, name), offline)
            shots.append((name, tw, th))
        for old in os.listdir(d):
            if old.startswith("screen-") and old not in {n for n, _, _ in shots}:
                os.remove(os.path.join(d, old))
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(app_page(a, s, shots, store.get(str(a.get("school")))))
        if a.get("hidden"):
            continue  # eigene Seite ja, aber nicht in Liste und Icon-Wand
        cards.append(card(a, s, store.get(str(a.get("school")))))
        if a.get("school") and store.get(str(a["school"])):
            schools.append(school_card(a, s, store[str(a["school"])]))
        if len(wall) < 16:
            wall.append(f'<a href="apps/{a["slug"]}/" aria-label="{e(a["name"])}"><img src="apps/{a["slug"]}/{versioned(a["slug"], "icon.jpg")}" alt="" width="128" height="128"></a>')
    idx = os.path.join(ROOT, "index.html")
    with open(idx, encoding="utf-8") as f:
        t = f.read()
    t = replace_block(t, "APPS", "\n".join(cards))
    t = replace_block(t, "WALL", "\n".join(wall))
    t = replace_block(t, "SCHULEN", "\n".join(schools))
    t = re.sub(r'(<b id="n-apps">)\d+(</b>)', rf"\g<1>{len(cards)}\2", t)
    with open(idx, "w", encoding="utf-8") as f:
        f.write(t)
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap([a for a in apps if str(a["id"]) in store]))
    print(f"{len(cards)} App-Seiten geschrieben.")
    if UNKNOWN_WORDS:
        print("Unbekannte Wörter in Zwischenüberschriften (kleingeschrieben, bitte in "
              "werkzeuge/schreibweisen.txt ergänzen):", ", ".join(sorted(UNKNOWN_WORDS)))


if __name__ == "__main__":
    main()
