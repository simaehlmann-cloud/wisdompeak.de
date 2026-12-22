#!/usr/bin/env python3
"""Baut den Schülerbereich (schueler/): verschlüsselte Web-Fassungen ausgewählter Apps.

Dieses Repo ist öffentlich. Deshalb liegen hier nur verschlüsselte Dateien (*.enc);
der Quelltext der Apps und das Passwort gehören NICHT ins Repo, auch nicht in
Commit-Nachrichten oder Pull Requests.

Aufruf im Repo-Wurzelverzeichnis (fragt nach dem Passwort):
    python3 werkzeuge/schueler-apps.py
    python3 werkzeuge/schueler-apps.py --neues-passwort   # Passwort wechseln
Ohne Rückfrage über die Umgebungsvariable SCHUELER_PASSWORT.

Welche Apps enthalten sind, steht in werkzeuge/schueler-apps.json: repo = Ordner des
App-Repos (relativ zu diesem Repo), ordner = darin der Ordner mit der fertigen index.html,
ersetzen = kleine Anpassungen für den Browser (anzahl = erwartete Treffer, sonst 1),
bauen = Befehle, die danach laufen. Gearbeitet wird auf einer Kopie, das App-Repo bleibt
unverändert. Benötigt: pip install cryptography; für Apps mit bauen auch Node.js.

Verfahren: PBKDF2-SHA-256 -> AES-256-GCM. Aufbau einer .enc-Datei: 12 Byte IV + Geheimtext.
"""
import base64
import getpass
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from cryptography.exceptions import InvalidTag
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
<script src="../schueler.js?v=2"></script>
<script>Schueler.starteApp('{slug}');</script>
</body>
</html>
"""


def lies(pfad):
    with open(pfad, encoding="utf-8") as f:
        return f.read()


def vorbereiten(app, kopie):
    """Kopiert das App-Repo, passt es für den Browser an und baut es, falls nötig."""
    repo = os.path.normpath(os.path.join(ROOT, app["repo"]))
    if not os.path.isdir(repo):
        sys.exit(f"Quelle fehlt: {repo} (Repo der App daneben klonen)")
    shutil.copytree(repo, kopie, ignore=shutil.ignore_patterns(".git", "node_modules", "dist"))
    for r in app.get("ersetzen", []):
        pfad = os.path.join(kopie, r["datei"])
        text = lies(pfad)
        if text.count(r["alt"]) != r.get("anzahl", 1):
            sys.exit(f"{app['slug']}: Stelle in {r['datei']} {text.count(r['alt'])}-mal gefunden: {r['alt'][:60]}")
        with open(pfad, "w", encoding="utf-8") as f:
            f.write(text.replace(r["alt"], r["neu"]))
    umgebung = {k: v for k, v in os.environ.items() if k != "SCHUELER_PASSWORT"}
    for befehl in app.get("bauen", []):
        subprocess.run(befehl, shell=True, cwd=kopie, env=umgebung, check=True)
    return os.path.join(kopie, app["ordner"])


def zu_einer_datei(app, basis):
    """Fasst index.html, CSS und Skripte einer App zu einer HTML-Datei zusammen."""
    def teil(attribute, name):
        return lies(os.path.join(basis, re.search(name + r'="([^"]+)"', attribute)[1]))

    def skript(m):
        js = re.sub(r"</(script)", r"<\\/\1", teil(m[1], "src"), flags=re.I)
        if "<!--" in js:
            sys.exit(f"{app['slug']}: Skript lässt sich nicht einbetten ({m[1].strip()})")
        art = ' type="module"' if 'type="module"' in m[1] else ""
        return f"<script{art}>\n{js}\n</script>"

    def verweis(m):
        if 'rel="stylesheet"' in m[0]:
            css = teil(m[0], "href")
            if "</style" in css.lower():
                sys.exit(f"{app['slug']}: CSS lässt sich nicht einbetten")
            return "<style>\n" + css + "\n</style>"
        return ""  # Manifest und Icons der App: hier gilt das Icon der Homepage

    seite = lies(os.path.join(basis, "index.html"))
    seite = re.sub(r"<link\b[^>]*>", verweis, seite)
    seite = re.sub(r'<script\b([^>]*\bsrc="[^>]*)></script>', skript, seite)
    kopf = '<meta name="robots" content="noindex">\n<link rel="icon" href="../' + app["icon"] + '">\n</head>'
    return seite.replace("</head>", kopf, 1)


def main():
    passwort = (os.environ.get("SCHUELER_PASSWORT") or getpass.getpass("Passwort des Schülerbereichs: ")).strip()
    if not passwort:
        sys.exit("Kein Passwort angegeben.")
    apps = json.loads(lies(CONF))

    schluesseldatei = os.path.join(OUT, "schluessel.json")
    neu = "--neues-passwort" in sys.argv[1:] or not os.path.exists(schluesseldatei)
    if neu:
        salz, runden = os.urandom(16), RUNDEN
    else:  # gleiches Salz = gleicher Schlüssel: niemand muss sich nach einem Update neu anmelden
        alt = json.loads(lies(schluesseldatei))
        salz, runden = base64.b64decode(alt["salz"]), alt["runden"]
    schluessel = PBKDF2HMAC(hashes.SHA256(), 32, salz, runden).derive(passwort.encode("utf-8"))
    aes = AESGCM(schluessel)
    if not neu:
        with open(os.path.join(OUT, "kacheln.enc"), "rb") as f:
            probe = f.read()
        try:
            aes.decrypt(probe[:12], probe[12:], None)
        except InvalidTag:
            sys.exit("Das Passwort passt nicht zum bisherigen. Zum Wechseln: --neues-passwort")

    with tempfile.TemporaryDirectory() as tmp:
        seiten = {a["slug"]: zu_einer_datei(a, vorbereiten(a, os.path.join(tmp, a["slug"]))) for a in apps}

    def schreibe(pfad, text):
        iv = os.urandom(12)
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "wb") as f:
            f.write(iv + aes.encrypt(iv, text.encode("utf-8"), None))

    for app in apps:
        ordner = os.path.join(OUT, app["slug"])
        schreibe(os.path.join(ordner, "app.enc"), seiten[app["slug"]])
        with open(os.path.join(ordner, "index.html"), "w", encoding="utf-8") as f:
            f.write(SEITE.format(name=html.escape(app["name"]), slug=app["slug"]))
        print("verschlüsselt:", app["slug"])
    kacheln = [{k: a[k] for k in ("slug", "name", "tag", "text", "icon")} for a in apps]
    schreibe(os.path.join(OUT, "kacheln.enc"), json.dumps(kacheln, ensure_ascii=False))
    with open(schluesseldatei, "w", encoding="utf-8") as f:
        json.dump({"salz": base64.b64encode(salz).decode(), "runden": runden}, f)
        f.write("\n")


if __name__ == "__main__":
    main()
