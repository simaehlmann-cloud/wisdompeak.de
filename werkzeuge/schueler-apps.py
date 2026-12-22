#!/usr/bin/env python3
"""Baut den Schülerbereich (schueler/): verschlüsselte Web-Fassungen ausgewählter Apps.

Dieses Repo ist öffentlich. Deshalb liegen hier nur verschlüsselte Dateien (*.enc);
der Quelltext der Apps und das Passwort gehören NICHT ins Repo, auch nicht in
Commit-Nachrichten oder Pull Requests.

Aufruf im Repo-Wurzelverzeichnis (fragt nach dem Passwort):
    python3 werkzeuge/schueler-apps.py
Ohne Rückfrage über die Umgebungsvariable SCHUELER_PASSWORT.

Welche Apps enthalten sind, steht in werkzeuge/schueler-apps.json: quelle = Ordner mit
der index.html der App (relativ zum Repo), ersetzen = kleine Anpassungen für den Browser.
Benötigt: pip install cryptography

Verfahren: PBKDF2-SHA-256 -> AES-256-GCM. Aufbau einer .enc-Datei: 12 Byte IV + Geheimtext.
"""
import base64
import getpass
import html
import json
import os
import re
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONF = os.path.join(ROOT, "werkzeuge", "schueler-apps.json")
OUT = os.path.join(ROOT, "schueler")
RUNDEN = 1_000_000

SEITE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} – Schülerbereich</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="#1f2c4d">
<link rel="icon" href="../../logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="../../style.css?v=9">
</head>
<body>
<main class="legal"><p id="status" role="status">{name} wird geladen …</p>
<noscript><p>Bitte JavaScript aktivieren.</p></noscript></main>
<script src="../schueler.js?v=1"></script>
<script>Schueler.starteApp('{slug}');</script>
</body>
</html>
"""


def lies(pfad):
    with open(pfad, encoding="utf-8") as f:
        return f.read()


def zu_einer_datei(app):
    """Fasst index.html, CSS und Skripte einer App zu einer HTML-Datei zusammen."""
    basis = os.path.normpath(os.path.join(ROOT, app["quelle"]))
    if not os.path.isfile(os.path.join(basis, "index.html")):
        sys.exit(f"Quelle fehlt: {basis} (Repo der App daneben klonen)")
    offen = list(app.get("ersetzen", []))

    def teil(name):
        text = lies(os.path.join(basis, name))
        for r in [r for r in offen if r["datei"] == name]:
            if text.count(r["alt"]) != 1:
                sys.exit(f"{app['slug']}: Stelle in {name} nicht eindeutig gefunden: {r['alt'][:60]}")
            text = text.replace(r["alt"], r["neu"])
            offen.remove(r)
        return text

    def skript(m):
        js = teil(m[1])
        if re.search(r"</script|<!--", js, re.I):
            sys.exit(f"{app['slug']}: {m[1]} lässt sich nicht einbetten")
        return "<script>\n" + js + "\n</script>"

    seite = lies(os.path.join(basis, "index.html"))
    seite = re.sub(r'<link rel="manifest"[^>]*>\n?', "", seite)
    seite = re.sub(r'<link rel="icon"[^>]*>', '<meta name="robots" content="noindex">\n<link rel="icon" href="../' + app["icon"] + '">', seite)
    seite = re.sub(r'<link rel="stylesheet" href="([^"]+)">', lambda m: "<style>\n" + teil(m[1]) + "\n</style>", seite)
    seite = re.sub(r'<script src="([^"]+)"></script>', skript, seite)
    if offen:
        sys.exit(f"{app['slug']}: Ersetzungen ohne passende Datei: {[r['datei'] for r in offen]}")
    return seite


def main():
    passwort = (os.environ.get("SCHUELER_PASSWORT") or getpass.getpass("Passwort des Schülerbereichs: ")).strip()
    if not passwort:
        sys.exit("Kein Passwort angegeben.")
    apps = json.loads(lies(CONF))

    salz = os.urandom(16)
    schluessel = PBKDF2HMAC(hashes.SHA256(), 32, salz, RUNDEN).derive(passwort.encode("utf-8"))
    aes = AESGCM(schluessel)

    def schreibe(pfad, text):
        iv = os.urandom(12)
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "wb") as f:
            f.write(iv + aes.encrypt(iv, text.encode("utf-8"), None))

    for app in apps:
        ordner = os.path.join(OUT, app["slug"])
        schreibe(os.path.join(ordner, "app.enc"), zu_einer_datei(app))
        with open(os.path.join(ordner, "index.html"), "w", encoding="utf-8") as f:
            f.write(SEITE.format(name=html.escape(app["name"]), slug=app["slug"]))
        print("verschlüsselt:", app["slug"])
    kacheln = [{k: a[k] for k in ("slug", "name", "tag", "text", "icon")} for a in apps]
    schreibe(os.path.join(OUT, "kacheln.enc"), json.dumps(kacheln, ensure_ascii=False))
    with open(os.path.join(OUT, "schluessel.json"), "w", encoding="utf-8") as f:
        json.dump({"salz": base64.b64encode(salz).decode(), "runden": RUNDEN}, f)
        f.write("\n")


if __name__ == "__main__":
    main()
