"""Bildabnahme: jedes Szenenbild wird einzeln geprueft. Ohne Freigabe wird nicht gerendert."""
import hashlib, os
import cv2
from . import cover

POINTS = [
    "Szene: zeigt das Bild genau das, was in dieser Szene erzaehlt wird? Fehlt etwas, ist jemand zu viel?",
    "Figur: Gesicht, Haare, Kleidung und Alter wie im Besetzungsblatt? Kopfbedeckung und Brille richtig? Groessenverhaeltnis der Figuren richtig?",
    "Anatomie: fuenf Finger, richtige Zahl an Armen und Beinen, Augen, Zaehne, Handhaltung?",
    "Logik: Ort, Epoche, Tageszeit und Requisiten passend? Nichts, was nur in eine andere Szene gehoert?",
    "Anschluss: passt es zum Bild davor und danach (Kleidung, Verletzungen, Wetter, Seiten)?",
    "Schrift: keine erfundenen Woerter, keine Sprechblasen, kein Rest von Rahmen oder Steg am Rand?",
    "Stil: gleiche Linien, Raster und Farben wie die uebrigen Bilder, nicht fotorealistisch?",
    "Lesbarkeit: Gesichter hell genug, Hauptmotiv sofort erkennbar, Platz fuer die Sprechblase?",
    "Verwechslung: sind zwei Figuren einander zu aehnlich?",
]


def digest(p):
    with open(p, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def picture(P, k):
    if k == "cover":
        p = cover.spec(P)["path"]
        return p if os.path.exists(p) else None
    return P.image(int(k))


def state(P):
    """Status laden. Wurde ein Bild nach der Freigabe ausgetauscht, ist die Freigabe hinfaellig."""
    st = P.load("review.json") if os.path.exists(P.path("work", "review.json")) else {}
    for k in [str(s["id"]) for s in P.scenes] + (["cover"] if P.d.get("cover") else []):
        e = st.setdefault(k, dict(status="offen", tries=0, log=[]))
        p = picture(P, k)
        if p and e["status"] == "ok":
            h = digest(p)
            if not e.get("sha"):
                e["sha"] = h             # in Flow freigegeben, Datei kam danach
            elif e["sha"] != h:
                e.update(status="offen", sha=None)
                e["log"].append("Bilddatei wurde ausgetauscht, bitte neu pruefen")
    P.save("review.json", st)
    return st


def run(P, args):
    st = state(P)
    if len(args) >= 2:
        sid, what, note = args[0], args[1], " ".join(args[2:])
        if sid not in st:
            raise SystemExit(f"Szene {sid} gibt es nicht")
        if what not in ("ok", "fix"):
            raise SystemExit('review ORDNER SZENE ok   oder   review ORDNER SZENE fix "was falsch ist"')
        e = st[sid]
        if what == "fix":
            if not note:
                raise SystemExit("Bitte dazuschreiben, was falsch ist")
            e["tries"] += 1
        p = picture(P, sid)
        e.update(status=what, sha=digest(p) if p and what == "ok" else None)
        e["log"].append(f"{what}: {note}".rstrip(": "))
        P.save("review.json", st)
        if e["tries"] >= 3 and what == "fix":
            print("Dritter Fehlversuch: nicht weiter im Editor flicken, sondern den Prompt aendern und die Seite neu erzeugen.")
    todo = [k for k, e in st.items() if e["status"] != "ok"]
    print(f"{len(st) - len(todo)} von {len(st)} Bildern freigegeben")
    if not args:
        print("\nJedes Bild EINZELN gross ansehen und pruefen:")
        for i, x in enumerate(POINTS, 1):
            print(f"  {i}. {x}")
    for k in todo[:1 if args else None]:
        p = picture(P, k)
        s = dict(prompt=cover.prompt(P) + " (Jeden Buchstaben mitlesen!)") if k == "cover" else P.by_id[int(k)]
        print(f"\nSzene {k} [{st[k]['status']}]" + (f" zuletzt: {st[k]['log'][-1]}" if st[k]["log"] else ""))
        print("  soll zeigen:", s["prompt"])
        for c in P.d.get("cast", []):
            if c["name"].upper() in s["prompt"]:
                print(f"  {c['name']}: {c['look']}")
        if p:
            im, q = cv2.imread(p), P.out("work", "review", f"{k.zfill(2)}.jpg")
            cv2.imwrite(q, cv2.resize(im, (1600, int(1600 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA), [1, 90])
            print("  ansehen:", q)


def gate(P):
    todo = [k for k, e in state(P).items() if e["status"] != "ok"]
    if todo:
        raise SystemExit(f"Noch nicht freigegeben: Szene {', '.join(todo)}. Erst mit 'review' pruefen "
                         "(fuer einen Entwurf: --entwurf anhaengen).")
