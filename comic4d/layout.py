"""Comicseiten und Comicwand anordnen. Welt-Einheit: 1 = Seitenbreite.

Eine Seite ist ein Schnittbaum: {"rows": [[Anteil], [Anteil, {"cols": [[Anteil], ...]}]]}. Gelesen wird in Baumreihenfolge.
"""
import math, os
from .core import AR

GUT, MARGIN = .012, .016
PX, PY = 1.08, AR * 1.12           # Abstand der Seiten auf der Wand
MIN_W, MIN_H = .19, .28            # kleiner wird ein Panel im Film zu unscharf (Anteile der Seite)


def R(*c):
    return {"rows": [list(x) if isinstance(x, tuple) else [x] for x in c]}


def C(*c):
    return {"cols": [list(x) if isinstance(x, tuple) else [x] for x in c]}


# Vorlagen je Panelzahl. Immer ein klar groesstes Panel, nie ein gleichmaessiges Raster.
LAYOUTS = {
    3: {"auftakt3": R(.6, (.4, C(.64, .36))),                              # grosses Breitbild oben
        "saeule3": C((.66, R(.4, .6)), .34)},                              # hohes Panel rechts
    4: {"auftakt4": R(.58, (.42, C(.36, .24, .40))),
        "saeule4": C(.32, (.68, R(.58, (.42, C(.40, .60))))),              # hohes Panel links
        "pointe4": R((.42, C(.28, .44, .28)), .58),                        # grosses Breitbild am Schluss
        "blick4": C((.64, R((.4, C(.60, .40)), .6)), .36)},                # hohes Panel als Schluss
    5: {"held5": C((.62, R(.62, (.38, C(.42, .58)))), (.38, R(.38, .62))),
        "auftakt5": R((.58, C(.68, .32)), (.42, C(.26, .44, .30))),
        "mitte5": C((.33, R(.58, .42)), .27, (.40, R(.36, .64))),          # hohes Panel in der Mitte
        "pointe5": R((.42, C(.44, .22, .34)), (.58, C(.30, .70)))},
    6: {"auftakt6": R((.58, C((.64), (.36, R(.5, .5)))), (.42, C(.26, .44, .30))),
        "pointe6": R((.42, C(.30, .26, .44)), (.58, C((.36, R(.5, .5)), .64)))}}


def _pages(P):
    """[(Szenen, Aufteilung)]. Ohne "pages" in project.json verteilt das Werkzeug selbst."""
    if P.d.get("pages"):
        raw = [(list(p["scenes"]), p.get("layout")) if isinstance(p, dict) else (list(p), None) for p in P.d["pages"]]
    else:
        raw, run = [], []

        def flush():
            while run:
                n = len(run)
                k = 5 if n == 5 or n >= 9 and n % 4 else 4 if n in (4, 7, 8) or n > 8 else n if n in (3, 6) else 1
                raw.append(([run.pop(0) for _ in range(k)], None))
        for s in P.scenes:
            if s.get("splash"):
                flush()
                raw.append(([s["id"]], None))
            else:
                run.append(s["id"])
        flush()
    out, used = [], {}
    for ids, lay in raw:
        n = len(ids)
        if n == 1:
            lay = None
        elif lay is None:                                     # Vorlagen reihum, damit keine zwei Seiten gleich aussehen
            if n not in LAYOUTS:
                raise SystemExit(f"Seite {ids}: 3 bis 6 Panels je Seite, sonst layout angeben")
            lay = list(LAYOUTS[n].values())[used.get(n, 0) % len(LAYOUTS[n])]
            used[n] = used.get(n, 0) + 1
        elif isinstance(lay, str):
            name, lay = lay, {k: v for L in LAYOUTS.values() for k, v in L.items()}.get(lay)
            if lay is None:
                raise SystemExit(f"Seite {ids}: Vorlage '{name}' gibt es nicht")
        if lay and len(rects(lay)) != n:
            raise SystemExit(f"Seite {ids}: layout hat {len(rects(lay))} Panels fuer {n} Szenen")
        out.append((ids, lay))
    return out


def pages(P):
    return [p for p, _ in _pages(P)]


def page_layouts(P):
    return [q for _, q in _pages(P)]


def by_hand(P, nr):
    """Von Hand angegebene Panelflaechen einer Seite (boxes) oder None."""
    q = (P.d.get("pages") or [None] * nr)[nr - 1]
    return q.get("boxes") if isinstance(q, dict) else None


def drawn_layouts(P):
    """Aufteilung wie wirklich gezeichnet (aus work/panels.json), sonst wie bestellt."""
    got = P.load("panels.json") if os.path.exists(P.path("work", "panels.json")) else {}
    out = []
    for nr, (ids, lay) in enumerate(_pages(P), 1):
        q = got.get(str(nr))
        out.append(q["drawn"] if q and q["scenes"] == ids and q["ordered"] == lay else lay)
    return out


def split(node):
    """Richtung, normierte Anteile und Unterknoten eines Schnitts."""
    d = "rows" if "rows" in node else "cols"
    w = [c[0] for c in node[d]]
    return d, [x / sum(w) for x in w], [c[1] if len(c) > 1 else None for c in node[d]]


def rects(node, x=0., y=0., w=1., h=1., gx=0., gy=0.):
    """Panelflaechen (x, y, w, h) in Lesereihenfolge. gx, gy: Stegbreite."""
    if not node:
        return [(x, y, w, h)]
    d, W, K = split(node)
    out, free = [], (h - gy * (len(W) - 1)) if d == "rows" else (w - gx * (len(W) - 1))
    for p, k in zip(W, K):
        if d == "rows":
            out += rects(k, x, y, w, p * free, gx, gy)
            y += p * free + gy
        else:
            out += rects(k, x, y, p * free, h, gx, gy)
            x += p * free + gx
    return out


def problems(P):
    """Hinweise zu Seiten, die nach Raster aussehen oder zu kleine Panels haben."""
    W = []
    for i, (ids, lay) in enumerate(_pages(P), 1):
        if len(ids) == 1:
            if not P.by_id[ids[0]].get("splash"):
                W.append(f"Szene {ids[0]} steht allein auf einer Seite und kostet ein ganzes Bild: Szenenzahl anpassen")
            continue
        r = rects(lay)
        a = [q[2] * q[3] for q in r]
        if max(a) < 1.6 * min(a):
            W.append(f"Seite {i}: Panels fast gleich gross, ein Panel sollte klar das groesste sein")
        for s, q in zip(ids, r):
            if q[2] < MIN_W or q[3] < MIN_H:
                W.append(f"Seite {i}, Szene {s}: Panel sehr klein ({q[2]:.0%} x {q[3]:.0%} der Seite), wird im Film unscharf")
    return W


def layout(P):
    PG = pages(P)
    order = [s["id"] for s in P.scenes]
    if sorted(x for p in PG for x in p) != sorted(order):
        raise SystemExit("pages muss jede Szene genau einmal enthalten")
    if [x for p in PG for x in sorted(p, key=order.index)] != order:      # innerhalb einer Seite ist die Folge frei
        raise SystemExit("pages: die Seiten muessen der Erzaehlung folgen")
    cols = math.ceil(math.sqrt(len(PG)))
    rows = math.ceil(len(PG) / cols)
    grid = []
    for r in range(rows):                                    # Schlangenlinie: kurze Kamerawege
        n = min(cols, len(PG) - r * cols)
        xs = [(c + (cols - n) / 2) * PX for c in range(n)]
        grid += [(x, r * PY) for x in (xs[::-1] if r % 2 else xs)]
    O = {}
    for i, (pg, lay, (X, Y)) in enumerate(zip(PG, drawn_layouts(P), grid)):
        Q = rects(lay, 0., 0., 1 - 2 * MARGIN, AR - 2 * MARGIN, GUT, GUT)
        for s, q in zip(pg, Q):
            O[s] = dict(page=i, x=X + MARGIN + q[0], y=Y + MARGIN + q[1], w=q[2], h=q[3])
    wall = dict(cx=((cols - 1) * PX + 1) / 2, cy=((rows - 1) * PY + AR) / 2,
                zoom=.92 / max((cols - 1) * PX + 1, ((rows - 1) * PY + AR) / AR))
    return PG, grid, O, wall
