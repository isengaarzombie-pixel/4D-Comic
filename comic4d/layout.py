"""Comicseiten und Comicwand anordnen. Welt-Einheit: 1 = Seitenbreite."""
import math
from .core import AR

GUT, MARGIN = .012, .016
PX, PY = 1.08, AR * 1.12           # Abstand der Seiten auf der Wand
SPLIT4 = [(.56, .44), (.44, .56), (.5, .5)]


def pages(P):
    """Szenen auf Seiten verteilen: "splash" bekommt eine ganze Seite, der Rest Vierer- und Fuenferseiten."""
    if P.d.get("pages"):
        return [list(p) for p in P.d["pages"]]
    out, run = [], []

    def flush():
        while run:
            n = len(run)
            k = 5 if n == 5 or n >= 9 and n % 4 else 4 if n >= 4 else 1
            out.append([run.pop(0) for _ in range(k)])
    for s in P.scenes:
        if s.get("splash"):
            flush()
            out.append([s["id"]])
        else:
            run.append(s["id"])
    flush()
    return out


def layout(P):
    PG = pages(P)
    seen = [x for p in PG for x in p]
    if seen != [s["id"] for s in P.scenes]:
        raise SystemExit("pages muss jede Szene genau einmal in Erzaehlreihenfolge enthalten")
    if any(len(p) not in (1, 4, 5) for p in PG):
        raise SystemExit("Eine Seite hat 1, 4 oder 5 Bilder (sonst wird zu stark beschnitten)")
    cols = math.ceil(math.sqrt(len(PG)))
    rows = math.ceil(len(PG) / cols)
    grid = []
    for r in range(rows):                                    # Schlangenlinie: kurze Kamerawege
        n = min(cols, len(PG) - r * cols)
        xs = [(c + (cols - n) / 2) * PX for c in range(n)]
        grid += [(x, r * PY) for x in (xs[::-1] if r % 2 else xs)]
    O, v = {}, 0
    for i, (pg, (X, Y)) in enumerate(zip(PG, grid)):
        W, H = 1 - 2 * MARGIN, AR - 2 * MARGIN
        if len(pg) == 1:
            R = [(0, 0, W, H)]
        elif len(pg) == 4:
            a, b = SPLIT4[v % 3]
            v += 1
            h, R = (H - GUT) / 2, []
            for row, p in enumerate((a, b)):
                w = (W - GUT) * p
                R += [(0, row * (h + GUT), w, h), (w + GUT, row * (h + GUT), W - GUT - w, h)]
        else:
            h1 = (H - GUT) * .6
            w2, w3 = (W - GUT) / 2, (W - 2 * GUT) / 3
            R = [(0, 0, w2, h1), (w2 + GUT, 0, w2, h1)] + [(k * (w3 + GUT), h1 + GUT, w3, H - GUT - h1) for k in range(3)]
        for s, q in zip(pg, R):
            O[s] = dict(page=i, x=X + MARGIN + q[0], y=Y + MARGIN + q[1], w=q[2], h=q[3])
    wall = dict(cx=((cols - 1) * PX + 1) / 2, cy=((rows - 1) * PY + AR) / 2,
                zoom=.92 / max((cols - 1) * PX + 1, ((rows - 1) * PY + AR) / AR))
    return PG, grid, O, wall
