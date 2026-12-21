# wisdompeak.de

Homepage von Wisdompeak Apps unter **https://wisdompeak.de/** (GitHub Pages, Domain bei netcup).

| Datei | Zweck |
|---|---|
| `CNAME` | Eigene Domain für GitHub Pages – nicht löschen |
| `index.html`, `style.css`, `site.js` | Startseite mit allen Apps, Für Schulen, YouTube, Über mich, Kontakt |
| `impressum.html`, `datenschutz.html` | Impressum und Datenschutzerklärung der Website |
| `404.html` | Fehlerseite für nicht vorhandene Adressen (Pfade absolut mit `/`) |
| `apps/<app>/` | Eine Seite pro App (erzeugt, siehe unten) |
| `robots.txt`, `sitemap.xml` | Für Suchmaschinen (Sitemap wird erzeugt) |
| `logo.svg`, `og-image.png`, `apple-touch-icon.png`, `simon.jpg` | Logo, Vorschaubild für geteilte Links, Homescreen-Icon, Foto |

## Was bewusst im alten Repo bleibt

Im Repo `simaehlmann-cloud.github.io` bleiben:

- `.well-known/apple-app-site-association` – Universal Links von Drawmory und MatheSnack (QR-Codes in den Apps zeigen auf github.io; iOS folgt keinen Weiterleitungen)
- `rechtliches/<app>/` – Datenschutz-URLs, die in App Store Connect eingetragen sind
- die Projektseiten der Apps (`/Drawmory/`, `/FairSeat/`, `/TacticBoard/` …) aus deren eigenen Repos

Deshalb darf im Repo `simaehlmann-cloud.github.io` **keine** Custom Domain eingetragen werden.
Die App-Seiten hier verlinken diese Rechtstexte absolut (`LEGACY` in `werkzeuge/app-seiten.py`).

## App-Seiten aktualisieren (`apps/…`)

1. `werkzeuge/apps.json` bearbeiten (Reihenfolge, Kategorie `lernen`/`schule`/`sport`/`freizeit`,
   `also` = weitere Kategorien, Kurztext, `play` = Google-Play-Paket, `school` = App-Store-ID der
   Schul-Edition, `legal` = Ordner unter `rechtliches/` im alten Repo, `privacy` = Pfad der
   Datenschutzerklärung auf der Projektseite, `iap`, `edu_discount`, `hidden`).
2. Im Repo-Wurzelverzeichnis `python3 werkzeuge/app-seiten.py` ausführen (lädt Beschreibung,
   Screenshots, Icon, Version und Preis aus dem App Store; `--offline` nutzt die gespeicherten Daten).
3. Bei CSS-Änderungen `style.css?v=N` überall hochzählen (Handy-Cache).
