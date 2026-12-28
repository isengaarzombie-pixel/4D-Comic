"""Sound-Bibliothek: Geraeusche, Atmos und Musik ueber mehrere Filme hinweg wiederverwenden."""
import math, os, re, shutil
from .library_kit import bibliothek as B

NAME = "Sound Bibliothek"
KIT = os.path.join(os.path.dirname(__file__), "library_kit")
FOLDERS = ["01 Atmosphaeren", "02 Tueren und Haus", "03 Schritte und Bewegung", "04 Telefon und Geraete", "05 Gegenstaende",
           "06 Atem und Stimmen", "07 Monster und Horror", "08 Wasser Wetter und Natur", "09 Fahrzeuge", "10 Effekte und Akzente",
           "11 Musik", "12 Sprecher", "99 Unsortiert"]
STOP = set("a an the of on in into with and or to at by from as no not one two its his her then very some single "
           "music voices close mic dry close-up up sound der die das und ein eine im am mit auf".split())


def is_library(p):
    return os.path.exists(os.path.join(p, "katalog.json"))


def locate(P):
    """Reihenfolge: "library" in project.json, COMIC4D_LIBRARY, dann Ordner neben und ueber dem Projekt."""
    fest = P.d.get("library") or os.environ.get("COMIC4D_LIBRARY")
    if fest:
        return os.path.normpath(os.path.join(P.root, os.path.expanduser(fest)))
    d = P.root
    for _ in range(4):
        d, alt = os.path.dirname(d), d
        if d == alt:
            break
        if is_library(os.path.join(d, NAME)):
            return os.path.join(d, NAME)
    return os.path.join(os.path.dirname(P.root), NAME)


def use(p):
    B.ROOT, B.KAT = p, os.path.join(p, "katalog.json")
    return B.laden()


def create(p):
    if os.path.isdir(p) and os.listdir(p):
        raise SystemExit(f"{p} ist nicht leer und keine Sound-Bibliothek. Nichts veraendert.")
    for f in FOLDERS:
        os.makedirs(os.path.join(p, f), exist_ok=True)
    for a, b in (("bibliothek.py", "bibliothek.py"), ("vorlage.html", "vorlage.html"), ("LIES_MICH.md", "LIES MICH.md")):
        shutil.copyfile(os.path.join(KIT, a), os.path.join(p, b))
    use(p)
    B.speichern([])
    print("Neue Sound-Bibliothek angelegt:", p)


def wanted(P):
    """Alle Klaenge des Projekts: Schluessel, Zieldatei, Angaben, Kategorie-Vorgabe."""
    for k, v in P.d.get("sfx", {}).items():
        yield k, P.path("sfx", k + ".mp3"), v, None
    for k, v in P.d.get("beds", {}).items():
        yield "bed:" + k, P.path("beds", k + ".mp3"), v, "Atmosphaeren"
    for i, v in enumerate(P.d.get("music", [])):
        yield f"act{i + 1}", P.path("music", f"act{i + 1}.mp3"), v, "Musik"


def words(t):
    return {w for w in re.findall(r"[a-z]{3,}", t.translate(B.UML).lower()) if w not in STOP}


def suggest(L, key, v, kat, n=4):
    pool = [s for s in L if (kat in s["datei"].split("/")[0] if kat else not re.match("(01|11|12) ", s["datei"]))]
    T = [words(" ".join([s["titel"], s.get("prompt", ""), " ".join(s.get("tags", []))])) for s in pool]
    W = words(" ".join([key.split(":")[-1], v.get("prompt", ""), v.get("title", ""), " ".join(v.get("tags", []))]))
    df = {w: sum(w in t for t in T) for w in W}
    R = [(sum(math.log(1 + len(pool) / df[w]) for w in W & t), s) for s, t in zip(pool, T)]
    R = sorted((r for r in R if r[0] > 0), key=lambda r: (-r[0], r[1]["name"]))
    return [s for r, s in R[:n] if r >= .45 * R[0][0]]


def overview(P, L):
    offen = [(k, v, kat) for k, z, v, kat in wanted(P) if not os.path.exists(z)]
    for k, v, kat in offen:
        print(f"\n{k}: {v.get('prompt', '')}")
        for s in suggest(L, k, v, kat):
            print(f"   {k}={s['name']}   ({s['titel']}, {s.get('dauer', '?')} s)  {s.get('prompt', '')[:110]}")
    da = sum(os.path.exists(z) for _, z, _, _ in wanted(P))
    print(f"\n{len(L)} Sounds in der Bibliothek. Im Projekt vorhanden: {da}, offen: {len(offen)}.")
    if offen:
        print("Nur uebernehmen, was die Handlung genau trifft: library PROJEKT take SCHLUESSEL=NAME ...   Den Rest erzeugen (items).")


def take(P, L, args):
    Z = {k: z for k, z, _, _ in wanted(P)}
    D = {s["name"]: s for s in L}
    jobs = []
    for a in args:
        k, _, n = a.partition("=")
        if k not in Z:
            raise SystemExit(f"'{k}' steht nicht in project.json. Moeglich: {', '.join(Z)}")
        if n not in D:
            raise SystemExit(f"'{n}' gibt es in der Bibliothek nicht")
        if os.path.exists(Z[k]):
            raise SystemExit(f"{Z[k]} gibt es schon. Nichts ueberschrieben.")
        jobs.append((os.path.join(B.ROOT, D[n]["datei"]), Z[k]))
    for q, z in jobs:
        os.makedirs(os.path.dirname(z), exist_ok=True)
        if q.lower().endswith(".mp3"):
            shutil.copyfile(q, z)
        else:
            import subprocess
            subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", q, "-b:a", "256k", z], check=True)
        print("uebernommen:", os.path.relpath(z, P.root))


def store(P, L):
    """Neue Klaenge des fertigen Films aufnehmen. Schon Vorhandenes erkennt die Pruefsumme."""
    kennt = {s.get("md5") for s in L}
    neu = 0
    if not any(d.endswith("Unsortiert") for d in os.listdir(B.ROOT)):
        os.makedirs(os.path.join(B.ROOT, "99 Unsortiert"))
    for k, z, v, kat in wanted(P):
        if not os.path.exists(z) or B.md5(z) in kennt:
            continue
        titel = v.get("title") or (f"{P.d['title']} Akt {k[3:]}" if kat == "Musik" else k.split(":")[-1])
        kategorie = B.ordner(kat or v.get("category") or "Unsortiert")
        basis, i = titel, 2
        while os.path.exists(os.path.join(B.ROOT, kategorie, B.slug(titel) + ".mp3")):
            titel, i = f"{basis} {i}", i + 1
        s = B.aufnehmen(L, z, kategorie, titel, tags=v.get("tags"), prompt=v.get("prompt"), projekt=P.d["title"])
        kennt.add(s["md5"])
        B.speichern(L)
        neu += 1
        print("aufgenommen:", s["datei"], "" if v.get("title") and (kat or v.get("category")) else "  (Titel oder Kategorie fehlt in project.json)")
    print(f"{neu} neue Sounds, {len(L)} insgesamt")
    if B.pruefen(L):
        raise SystemExit(1)


def run(P, args):
    p = locate(P)
    if not is_library(p):
        create(p)
    L = use(p)
    print("Bibliothek:", p)
    if not args:
        overview(P, L)
    elif args[0] == "take" and len(args) > 1:
        take(P, L, args[1:])
    elif args == ["save"]:
        store(P, L)
    else:
        raise SystemExit("library PROJEKT | library PROJEKT take SCHLUESSEL=NAME ... | library PROJEKT save")
