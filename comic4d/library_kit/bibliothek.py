#!/usr/bin/env python3
"""Sound-Bibliothek: suchen, in ein Projekt holen, neue Sounds aufnehmen.

  python bibliothek.py suche WORT [WORT ...]        Treffer anzeigen (Name, Beschreibung, Tags, Prompt)
  python bibliothek.py hole ZIELORDNER NAME [NAME=neuername ...]   Sounds in ein Projekt kopieren
  python bibliothek.py neu DATEI KATEGORIE "Titel" --tags "a, b" --prompt "..." --projekt "..."
  python bibliothek.py aktualisieren                von Hand hineingelegte Dateien aufnehmen, Uebersicht neu bauen
  python bibliothek.py pruefen                      fehlende oder doppelte Dateien melden

Braucht nur Python, zum Messen neuer Sounds zusaetzlich ffmpeg."""
import array, hashlib, json, math, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
KAT = os.path.join(ROOT, "katalog.json")
ARTEN = (".mp3", ".wav", ".flac", ".ogg", ".m4a")
UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"})


def laden():
    if not os.path.exists(KAT):
        return []
    with open(KAT, encoding="utf-8") as f:
        return json.load(f)["sounds"]


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def slug(t):
    return re.sub(r"[^A-Za-z0-9]+", "_", t.translate(UML)).strip("_")


def messen(p):
    """Dauer, Lautheit und Zeitpunkt des Haupttreffers. Ohne ffmpeg bleiben die Werte leer."""
    try:
        roh = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
        log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"],
                             capture_output=True, text=True, errors="replace").stderr
    except FileNotFoundError:
        return {}
    x = array.array("h")
    x.frombytes(roh[:len(roh) // 2 * 2])
    if not x:
        return {}
    h = [math.sqrt(sum(v * v for v in x[i:i + 160]) / 160) for i in range(0, max(1, len(x) - 160), 160)]
    m = max(h) or 1
    r = dict(dauer=round(len(x) / 8000, 2), start=round(next(i for i, v in enumerate(h) if v >= m * .06) * .02, 2),
             treffer=round(h.index(m) * .02, 2))
    for k, muster in (("lufs", r"\n\s+I:\s+(-?[\d.]+) LUFS"), ("peak", r"Peak:\s+(-?[\d.]+) dBFS")):
        z = re.findall(muster, log)
        if z:
            r[k] = float(z[-1])
    return r


def speichern(L):
    L.sort(key=lambda s: s["datei"].lower())
    with open(KAT, "w", encoding="utf-8") as f:
        json.dump(dict(hinweis="Pfade relativ zu diesem Ordner. dauer/start/treffer in Sekunden: start = erster hoerbarer Ton, treffer = lauteste Stelle.",
                       sounds=L), f, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, "vorlage.html"), encoding="utf-8") as f:
        t = f.read()
    daten = json.dumps(L, ensure_ascii=False).replace("</", "<\\/")
    with open(os.path.join(ROOT, "Uebersicht.html"), "w", encoding="utf-8") as f:
        f.write(t.replace("/*DATEN*/[]", daten))


def zeile(s):
    return (f"{s['name']}  |  {s['titel']}  |  {s.get('dauer', '?')} s, Treffer bei {s.get('treffer', '?')} s  |  {s['datei']}\n"
            f"      Tags: {', '.join(s.get('tags', []))}" + (f"\n      Prompt: {s['prompt']}" if s.get("prompt") else ""))


def suche(L, worte):
    W = [w.lower() for w in worte]
    n = []
    for s in L:
        text = " ".join([s["name"], s["titel"], s["datei"], " ".join(s.get("tags", [])), s.get("prompt", ""), s.get("projekt", "")]).lower()
        text += " " + text.translate(UML)
        k = sum(w in text for w in W)
        if k:
            n.append((-k, s["name"], s))
    for _, _, s in sorted(n, key=lambda a: a[:2]):
        print(zeile(s))
    print(f"{len(n)} Treffer")


def hole(L, ziel, namen):
    D = {s["name"]: s for s in L}
    os.makedirs(ziel, exist_ok=True)
    for a in namen:
        n, _, neu = a.partition("=")
        if n not in D:
            raise SystemExit(f"{n} gibt es nicht. Erst suchen.")
        q = os.path.join(ROOT, D[n]["datei"])
        z = os.path.join(ziel, (neu or n) + os.path.splitext(q)[1])
        if os.path.exists(z) and md5(z) != md5(q):
            raise SystemExit(f"{z} gibt es schon mit anderem Inhalt. Nichts ueberschrieben.")
        shutil.copyfile(q, z)
        print(z)


def eintrag(L, rel, titel, name=None, **k):
    vor = {s["name"] for s in L}
    basis = name = slug(name or titel).lower()
    i = 2
    while name in vor:
        name, i = f"{basis}_{i}", i + 1
    s = dict(name=name, titel=titel, datei=rel.replace(os.sep, "/"), tags=k.get("tags") or [], prompt=k.get("prompt") or "", projekt=k.get("projekt") or "",
             md5=md5(os.path.join(ROOT, rel)), **messen(os.path.join(ROOT, rel)))
    L.append(s)
    return s


def ordner(kat):
    D = [d for d in sorted(os.listdir(ROOT)) if re.match(r"\d\d ", d)]
    T = [d for d in D if kat.translate(UML).lower() in d.lower()]
    if len(T) != 1:
        raise SystemExit(f"Kategorie '{kat}' nicht eindeutig. Es gibt: " + ", ".join(D))
    return T[0]


def aufnehmen(L, datei, kat, titel, **k):
    h = md5(datei)
    for s in L:
        if s.get("md5") == h:
            raise SystemExit(f"Diese Datei ist schon da: {s['name']} ({s['datei']})")
    rel = os.path.join(ordner(kat), slug(titel) + os.path.splitext(datei)[1].lower())
    if os.path.exists(os.path.join(ROOT, rel)):
        raise SystemExit(f"{rel} gibt es schon. Bitte einen anderen Titel waehlen.")
    shutil.copyfile(datei, os.path.join(ROOT, rel))
    return eintrag(L, rel, titel, **k)


def neu(L, a):
    opt, frei = {}, []
    i = 0
    while i < len(a):
        if a[i] in ("--tags", "--prompt", "--projekt", "--name") and i + 1 < len(a):
            opt[a[i][2:]] = a[i + 1]
            i += 2
        else:
            frei.append(a[i])
            i += 1
    if len(frei) != 3:
        raise SystemExit(__doc__)
    opt["tags"] = [t.strip() for t in opt.get("tags", "").split(",") if t.strip()]
    print(zeile(aufnehmen(L, *frei, **opt)))
    speichern(L)


def dateien():
    for d in sorted(os.listdir(ROOT)):
        if re.match(r"\d\d ", d):
            for f in sorted(os.listdir(os.path.join(ROOT, d))):
                if f.lower().endswith(ARTEN):
                    yield d + "/" + f


def aktualisieren(L):
    da = {s["datei"] for s in L}
    for rel in dateien():
        if rel not in da:
            t = os.path.splitext(os.path.basename(rel))[0].replace("_", " ")
            print("neu:", zeile(eintrag(L, rel, t, projekt="von Hand")))
    speichern(L)
    print(f"{len(L)} Sounds, Uebersicht neu gebaut")


def pruefen(L):
    F, da, h = [], set(dateien()), {}
    for s in L:
        if s["datei"] not in da:
            F.append("fehlt: " + s["datei"])
            continue
        m = md5(os.path.join(ROOT, s["datei"]))
        if m != s.get("md5"):
            F.append("geaendert: " + s["datei"])
        if m in h:
            F.append(f"doppelt: {s['datei']} = {h[m]}")
        h[m] = s["datei"]
    F += ["nicht im Katalog: " + r for r in sorted(da - {s["datei"] for s in L})]
    print("\n".join(F) or f"alles in Ordnung, {len(L)} Sounds")
    return 1 if F else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    L = laden()
    if len(a) >= 2 and a[0] == "suche":
        suche(L, a[1:])
    elif len(a) >= 3 and a[0] == "hole":
        hole(L, a[1], a[2:])
    elif len(a) >= 4 and a[0] == "neu":
        neu(L, a[1:])
    elif a == ["aktualisieren"]:
        aktualisieren(L)
    elif a == ["pruefen"]:
        sys.exit(pruefen(L))
    else:
        print(__doc__)
