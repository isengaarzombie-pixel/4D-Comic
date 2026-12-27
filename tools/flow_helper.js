/* Helfer fuer Google Flow. Im Projekt-Tab per JavaScript ausfuehren.
   Bedient nur die Oberflaeche deines eigenen Projekts und umgeht keine Limits.
   Flow aendert sich gelegentlich: klappt etwas nicht, Bildschirmfoto machen und die Auswahl unten anpassen.
   Beim Neuladen der Seite gehen die Helfer verloren, dann einfach erneut ausfuehren. */
window.F4 = {
  prompts: {},                       // Inhalt von work/prompts.json hier eintragen
  ref: null,                         // Titel des Besetzungsblatts, z. B. /cast sheet/i
  url: {},                           // Szene -> Bildadresse, wird von map() gefuellt
  wait: ms => new Promise(r => setTimeout(r, ms)),

  /* Vorher per echtem Klick das "+" im Eingabefeld oeffnen. Haengt das Besetzungsblatt an und
     schreibt den Prompt. Danach per echter Eingabetaste abschicken. */
  async fill(id, withRef = true) {
    if (withRef) {
      await this.wait(2200);
      const o = [...document.querySelectorAll('button[role=option]')].find(b => this.ref.test(b.textContent));
      if (!o) return id + ': Besetzungsblatt nicht in der Liste';
      o.click();
      await this.wait(2000);
    }
    const e = document.querySelector('.ProseMirror');
    e.focus();
    document.execCommand('insertText', false, this.prompts[id]);
    await this.wait(1000);
    return id + ': ' + e.textContent.length + ' Zeichen, Bilder angehaengt: ' + withRef;
  },

  /* Bereich mit der Bilduebersicht: das hoechste scrollbare Element. */
  scroller() {
    return [...document.querySelectorAll('*')]
      .filter(e => e.scrollHeight > e.clientHeight + 50 && e.clientHeight > 300 &&
        ['auto', 'scroll'].includes(getComputedStyle(e).overflowY))
      .sort((a, b) => b.scrollHeight - a.scrollHeight)[0];
  },

  /* Alle fertigen Bilder einlesen, neueste zuerst. Fehlgeschlagene Kacheln haben kein Bild und zaehlen nicht.
     Flow laedt nur, was sichtbar ist, darum wird einmal durchgescrollt (rund 10 Sekunden bei 90 Bildern).
     Bricht dein Browserwerkzeug lange Aufrufe ab: window.job = F4.list() starten und spaeter abfragen. */
  async list() {
    const S = this.scroller(), M = new Map();
    for (let y = 0; y < S.scrollHeight; y += 600) {
      S.scrollTop = y;
      await this.wait(450);
      for (const i of document.images) {
        if (!i.src.includes('/asb/') || !i.alt) continue;
        const r = i.getBoundingClientRect();
        const t = Math.round((r.top + S.scrollTop) / 8), l = Math.round(r.left / 8);
        M.set(t + ',' + l, [i.src.replace(/=[^=]*$/, ''), t, l]);
      }
    }
    S.scrollTop = 0;
    return [...M.values()].sort((a, b) => a[1] - b[1] || a[2] - b[2]).map(a => a[0]);
  },

  /* ids in der Reihenfolge, in der sie abgeschickt wurden. Danach mit show() kontrollieren!
     Besetzungsblatt und Fehlversuche liegen auch in der Liste: Einzelne Bilder gezielt setzen mit F4.url[7] = ... */
  async map(ids) {
    const L = await this.list();
    [...ids].reverse().forEach((n, i) => { this.url[n] = L[i]; });
    return Object.keys(this.url).length + ' Bilder zugeordnet';
  },

  /* Ein Bild gross einblenden (Einzelpruefung) oder mehrere als Uebersicht. close() raeumt auf. */
  async show(ids) {
    this.close();
    const d = document.createElement('div');
    d.id = 'f4';
    d.style.cssText = 'position:fixed;inset:0;z-index:999999;background:#000;display:grid;gap:2px;align-content:start;grid-template-columns:' + (ids.length > 1 ? '1fr 1fr' : '1fr');
    document.body.append(d);
    for (const n of ids) {
      const w = document.createElement('div'), i = new Image(), b = document.createElement('b');
      w.style.position = 'relative';
      i.style.cssText = 'width:100%;display:block';
      i.src = this.url[n] + '=s1600-rw';
      b.textContent = n;
      b.style.cssText = 'position:absolute;left:0;top:0;background:#fff;color:#000;padding:1px 5px';
      w.append(i, b);
      d.append(w);
      await i.decode().catch(() => 0);
    }
    return ids.length;
  },
  close() { document.getElementById('f4')?.remove(); document.getElementById('f4dl')?.remove(); },

  /* Originale in voller Groesse zu EINER tar-Datei packen und einen Link einblenden.
     Den Link echt anklicken, dann erscheint "Speichern unter" fuer den Menschen am PC. */
  async pack(name = 'bilder.tar') {
    this.close();
    const enc = new TextEncoder(), parts = [], info = [];
    for (const n of Object.keys(this.url).sort((a, b) => a - b)) {
      const b = await (await fetch(this.url[n] + '=s0')).arrayBuffer(), h = new Uint8Array(512);
      const w = (o, s) => h.set(enc.encode(s), o);
      w(0, String(n).padStart(2, '0') + '.jpg'); w(100, '0000644\0'); w(108, '0000000\0'); w(116, '0000000\0');
      w(124, b.byteLength.toString(8).padStart(11, '0') + '\0'); w(136, '00000000000\0'); w(148, '        ');
      w(156, '0'); w(257, 'ustar\x0000');
      w(148, h.reduce((a, x) => a + x, 0).toString(8).padStart(6, '0') + '\0 ');
      parts.push(h, b, new Uint8Array((512 - b.byteLength % 512) % 512));
      info.push(n + ':' + Math.round(b.byteLength / 1024) + 'kB');
    }
    parts.push(new Uint8Array(1024));
    const a = document.createElement('a');
    a.id = 'f4dl';
    a.href = URL.createObjectURL(new Blob(parts, { type: 'application/x-tar' }));
    a.download = name;
    a.textContent = 'SPEICHERN: ' + name;
    a.style.cssText = 'position:fixed;z-index:999999;top:300px;left:200px;background:#fff;color:#000;padding:25px;font-size:22px';
    document.body.append(a);
    return info.join(' ');
  }
};
'F4 bereit'
