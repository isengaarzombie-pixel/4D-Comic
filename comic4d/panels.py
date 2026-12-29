"""Erzeugte Comicseiten in Einzelpanels schneiden: pages/SEITE 01.jpg -> images/01.jpg, 02.jpg ..."""
import glob, os, re
import cv2, numpy as np
from .layout import page_layouts, pages, split

DW = 1360           # Arbeitsbreite fuer die Suche nach Stegen
SLACK = .13         # so weit darf ein Steg neben der bestellten Stelle liegen (Anteil der Teilflaeche)


def find(P, nr):
    """Datei zur Seite: 'SEITE 01.png', 'seite_1.jpg' oder '01.jpg'."""
    pat = re.compile(rf"(?:.*seite[ _-]*)?0*{nr}(?!\d).*\.(?:jpe?g|png|webp)$", re.I)
    hit = sorted(f for f in glob.glob(P.path("pages", "*")) if pat.match(os.path.basename(f)))
    if len(hit) > 1:
        raise SystemExit(f"Seite {nr} gibt es mehrfach: {', '.join(map(os.path.basename, hit))}. Nur die gueltige liegen lassen.")
    return hit[0] if hit else None


def masks(im):
    """Papier (Farbe des Seitenrands) und dunkle Linien."""
    g = cv2.GaussianBlur(im, (3, 3), 0).astype(np.int16)
    e = max(3, int(.008 * im.shape[1]))
    paper = np.median(np.concatenate([g[:e].reshape(-1, 3), g[-e:].reshape(-1, 3), g[:, :e].reshape(-1, 3), g[:, -e:].reshape(-1, 3)]), 0)
    if paper.mean() < 120:
        raise ValueError("kein heller Seitenrand")
    return np.abs(g - paper).max(2) < 40, g.mean(2) < .45 * paper.mean()


def gutters(pap, ink, W, what):
    """Stege quer zu Achse 0. Ein Steg ist durchgehend Papier und auf beiden Seiten von Rahmenlinien begleitet;
    daran unterscheidet er sich von leerem Himmel in einem Panel."""
    n, row, reach = len(pap), pap.mean(1), int(.012 * DW)
    runs, i = [], 0
    while i < n:
        if row[i] > .9:
            j = i
            while j < n and row[j] > .9:
                j += 1
            a, b = ink[max(0, i - reach):i + 2], ink[j - 2:j + reach]
            if i > 0 and j < n and j - i < .045 * DW and min(a.any(0).mean(), b.any(0).mean()) > .7:
                runs.append((i + j) / 2)
            i = j
        else:
            i += 1
    out = []
    for k, e in enumerate(np.cumsum(W)[:-1]):
        c = [r for r in runs if abs(r / n - e) < SLACK and (not out or r > out[-1])]
        if not c:
            raise ValueError(f"Steg {k + 1} {what} nicht gefunden")
        out.append(min(c, key=lambda r: abs(r / n - e)))
    lo, hi = ([0] + out), (out + [n])
    extra = [r for r in runs if r not in out and .04 * n < r < .96 * n]
    if extra:
        raise ValueError(f"mehr Stege als bestellt {what}")
    return [(int(a), int(b)) for a, b in zip(lo, hi)]


def inner(pap, ink):
    """Innenkante der Rahmenlinie an allen vier Seiten einer Zelle. Vertraegt wackelige Linien und kleine Ueberstaende."""
    box = []
    for turn in range(4):                                  # links, oben, rechts, unten
        p, k = (pap, ink) if turn == 0 else (pap.T, ink.T) if turn == 1 else (pap[:, ::-1], ink[:, ::-1]) if turn == 2 else (pap[::-1].T, ink[::-1].T)
        h, w = p.shape
        d, lim = [], int(.35 * w)
        for y in range(int(.06 * h), int(.94 * h)):
            q = np.flatnonzero(k[y, :lim])                 # erste dunkle Stelle = Rahmen
            if len(q) and (q[0] == 0 or p[y, :q[0]].mean() > .5):
                x = q[0]
                while x < lim and k[y, x] and x - q[0] < .009 * DW:
                    x += 1
                d.append(x)
        if len(d) < .3 * h:
            raise ValueError("Panelrahmen nicht erkannt")
        m = np.median(d)
        box.append(int(np.percentile([x for x in d if abs(x - m) < .012 * DW], 92)) + 2)
    return box[0], box[1], pap.shape[1] - box[2], pap.shape[0] - box[3]


def boxes(im, node):
    """Panelflaechen in Lesereihenfolge, ohne Rahmenlinie."""
    k = im.shape[1] / DW
    pap, ink = masks(cv2.resize(im, (DW, round(im.shape[0] / k)), interpolation=cv2.INTER_AREA))
    out = []

    def go(node, x0, y0, x1, y1, where):
        p, i = pap[y0:y1, x0:x1], ink[y0:y1, x0:x1]
        if not node:
            a, b, c, d = inner(p, i)
            out.append(tuple(int(round(v * k)) for v in (x0 + a, y0 + b, x0 + c, y0 + d)))
            return
        d, W, K = split(node)
        rows = d == "rows"
        for j, ((a, b), c) in enumerate(zip(gutters(p if rows else p.T, i if rows else i.T, W, f"zwischen {'Reihen' if rows else 'Spalten'} {where}"), K)):
            sub = f"in {'Reihe' if rows else 'Spalte'} {j + 1}"
            go(c, *((x0, y0 + a, x1, y0 + b) if rows else (x0 + a, y0, x0 + b, y1)), sub)
    go(node, 0, 0, pap.shape[1], pap.shape[0], "der Seite")
    return out


def run(P):
    miss, bad = [], []
    for nr, (ids, lay) in enumerate(zip(pages(P), page_layouts(P)), 1):
        f = find(P, nr)
        if not f:
            miss.append(nr)
            continue
        im = cv2.imread(f)
        try:
            if im is None:
                raise ValueError("Datei nicht lesbar")
            if im.shape[1] < 2400:
                print(f"Hinweis: Seite {nr} ist nur {im.shape[1]} Bildpunkte breit. Fuer den Film in 2K oder groesser herunterladen.")
            B = boxes(im, lay) if lay else [(0, 0, im.shape[1], im.shape[0])]
        except ValueError as e:
            bad.append(f"Seite {nr}: {e}")
            continue
        for sid, (x0, y0, x1, y1) in zip(ids, B):
            old = P.image(sid)
            if old:
                os.remove(old)
            cv2.imwrite(P.out("images", f"{sid:02d}.jpg"), im[y0:y1, x0:x1], [1, 95])
        print(f"Seite {nr}: " + ", ".join(f"Szene {s} {b[2] - b[0]}x{b[3] - b[1]}" for s, b in zip(ids, B)))
    if miss:
        print("Es fehlen noch Seiten in pages/:", ", ".join(map(str, miss)))
    if bad:
        raise SystemExit("NICHT geschnitten, bestellte Aufteilung nicht gefunden:\n  " + "\n  ".join(bad)
                         + "\nSeite ansehen: Stimmen Zahl und Anordnung der Panels, sind die Stege hell, gerade und leer? "
                           "Ist die Seite gut, aber anders aufgeteilt, das layout der Seite anpassen statt neu zu erzeugen.")
