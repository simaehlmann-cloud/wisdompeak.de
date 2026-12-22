// Schülerbereich: Passwort -> Schlüssel -> Kacheln und Apps im Browser entschlüsseln.
// Gemerkt wird nur der abgeleitete Schlüssel (nicht das Passwort), bis man sich abmeldet.
window.Schueler = (() => {
  'use strict';
  const MERKER = 'wisdompeak.schueler', ZIEL = 'wisdompeak.schueler.ziel';
  const wurzel = new URL('.', document.currentScript.src);
  const b64 = { zu: b => btoa(String.fromCharCode(...new Uint8Array(b))), von: s => Uint8Array.from(atob(s), c => c.charCodeAt(0)) };

  const speicher = {
    lies() { try { return localStorage.getItem(MERKER); } catch (e) { return null; } },
    setze(v) { try { localStorage.setItem(MERKER, v); } catch (e) { /* dann eben nur für diese Seite */ } },
    leere() { try { localStorage.removeItem(MERKER); } catch (e) { /* egal */ } }
  };

  async function lade(pfad) {
    const r = await fetch(new URL(pfad, wurzel), { cache: 'no-cache' });
    if (!r.ok) throw new Error('Laden fehlgeschlagen: ' + r.status);
    return r;
  }

  async function ableiten(passwort) {
    const { salz, runden } = await (await lade('schluessel.json')).json();
    const roh = await crypto.subtle.importKey('raw', new TextEncoder().encode(passwort), 'PBKDF2', false, ['deriveBits']);
    return b64.zu(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: b64.von(salz), iterations: runden }, roh, 256));
  }

  // Ergebnis null = Schlüssel passt nicht (falsches oder inzwischen geändertes Passwort)
  async function entschluessle(pfad, schluessel) {
    const daten = await (await lade(pfad)).arrayBuffer();
    try {
      const k = await crypto.subtle.importKey('raw', b64.von(schluessel), 'AES-GCM', false, ['decrypt']);
      const klar = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: daten.slice(0, 12) }, k, daten.slice(12));
      return new TextDecoder().decode(klar);
    } catch (e) { return null; }
  }

  async function starteApp(slug) {
    // Aufgaben-Links (?eq=… oder #…) sollen die Anmeldung überstehen
    const zurAnmeldung = () => {
      try { sessionStorage.setItem(ZIEL, slug + '/' + location.search + location.hash); } catch (e) { /* dann ohne Aufgabe */ }
      location.replace(new URL('?app=' + slug, wurzel));
    };
    const schluessel = speicher.lies();
    if (!schluessel) return zurAnmeldung();
    let seite;
    try { seite = await entschluessle(slug + '/app.enc', schluessel); }
    catch (e) {
      document.getElementById('status').textContent = 'Die App konnte nicht geladen werden. Prüfe die Internetverbindung und lade die Seite neu.';
      return;
    }
    if (seite === null) { speicher.leere(); return zurAnmeldung(); }
    document.open(); document.write(seite); document.close();
  }

  function starteBereich() {
    const $ = id => document.getElementById(id);
    const formular = $('anmeldung'), feld = $('passwort'), meldung = $('meldung'), knopf = $('oeffnen');
    const ziel = new URLSearchParams(location.search).get('app');

    function zeige(kacheln, direkt) {
      if (direkt && kacheln.some(k => k.slug === ziel)) {
        let pfad = ziel + '/';
        try { const g = sessionStorage.getItem(ZIEL) || ''; sessionStorage.removeItem(ZIEL); if (g.startsWith(pfad)) pfad = g; } catch (e) { /* Startseite der App */ }
        location.replace(new URL(pfad, wurzel));
        return;
      }
      const el = (tag, attr, ...kinder) => { const x = Object.assign(document.createElement(tag), attr); x.append(...kinder); return x; };
      $('kacheln').replaceChildren(...kacheln.map(k => el('a', { className: 'app kachel', href: k.slug + '/' },
        el('img', { src: k.icon, alt: '', width: 76, height: 76 }),
        el('div', {}, el('h2', {}, k.name), el('span', { className: 'tag' }, k.tag), el('p', {}, k.text), el('b', { className: 'los' }, 'App starten')))));
      $('gesperrt').hidden = true; $('offen').hidden = false;
    }
    function sperre(text) {
      $('gesperrt').hidden = false; $('offen').hidden = true;
      meldung.textContent = text || '';
    }
    const OFFLINE = 'Keine Verbindung. Prüfe das Internet und versuche es noch einmal.';

    formular.addEventListener('submit', async e => {
      e.preventDefault();
      const passwort = feld.value.trim();
      if (!passwort) { meldung.textContent = 'Bitte gib das Passwort ein.'; feld.focus(); return; }
      if (!window.crypto || !crypto.subtle) { meldung.textContent = 'Dieser Browser ist zu alt für den Schülerbereich.'; return; }
      knopf.disabled = true; meldung.textContent = 'Passwort wird geprüft …';
      try {
        const schluessel = await ableiten(passwort);
        const text = await entschluessle('kacheln.enc', schluessel);
        if (text === null) { meldung.textContent = 'Das Passwort stimmt nicht. Achte auf Groß- und Kleinschreibung.'; feld.select(); }
        else { speicher.setze(schluessel); feld.value = ''; meldung.textContent = ''; zeige(JSON.parse(text), true); }
      } catch (err) { meldung.textContent = OFFLINE; }
      knopf.disabled = false;
    });
    $('zeigen').addEventListener('change', e => { feld.type = e.target.checked ? 'text' : 'password'; });
    $('abmelden').addEventListener('click', () => { speicher.leere(); sperre('Du bist abgemeldet.'); feld.focus(); });

    const gemerkt = speicher.lies();
    if (!gemerkt) return sperre();
    entschluessle('kacheln.enc', gemerkt).then(text => {
      if (text === null) { speicher.leere(); sperre(); } else zeige(JSON.parse(text), false);
    }, () => sperre(OFFLINE));
  }

  return { starteApp, starteBereich };
})();
