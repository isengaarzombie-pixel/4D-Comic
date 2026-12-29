"""Erzeugte Comicseiten in Einzelpanels schneiden: pages/SEITE 01.jpg -> images/01.jpg, 02.jpg ..."""
import glob, os, re
import cv2, numpy as np
from .layout import pages


def find(P, nr):
    """Datei zur Seite: 'SEITE 01.png', 'seite_1.jpg' oder '01.jpg'."""
    pat = re.compile(rf"(?:.*seite[ _-]*)?0*{nr}(?!\d).*\.(?:jpe?g|png|webp)$", re.I)
    hit = sorted(f for f in glob.glob(P.path("pages", "*")) if pat.match(os.path.basename(f)))
    if len(hit) > 1:
        raise SystemExit(f"Seite {nr} gibt es mehrfach: {', '.join(map(os.path.basename, hit))}. Nur die gueltige liegen lassen.")
    return hit[0] if hit else None


def gutter(g, lo, hi, what):
    """Hellste, gleichmaessigste Linie quer zu Achse 0 zwischen lo und hi. Liefert Anfang und Ende des Stegs."""
    s = g[lo:hi].std(1) - .35 * g[lo:hi].mean(1)
    a = b = lo + int(np.argmin(s))
    ref = np.median(g[a])

    def ok(i):
        return 0 <= i < len(g) and np.mean(np.abs(g[i] - ref) < 26) > .9
    if ref < 120 or not ok(a):
        raise ValueError(what)
    while ok(a - 1):
        a -= 1
    while ok(b + 1):
        b += 1
    return a, b


def boxes(im, k):
    """Panelflaechen einer Seite mit 4 (2+2) oder 5 (2+3) Panels in Lesereihenfolge, ohne Rahmenlinie."""
    H, W = im.shape[:2]
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (3, 3), 0).astype(np.float32)
    u, y, out = int(.005 * W), .5 if k == 4 else .6, []
    top = gutter(g, 0, int(.05 * H), "oberer Rand")[1]
    mid = gutter(g, int((y - .09) * H), int((y + .09) * H), "Steg zwischen den Reihen")
    bot = gutter(g, int(.95 * H), H, "unterer Rand")[0]
    for (a, b), n, row in ((top, mid[0]), 2, "oben"), ((mid[1], bot), k - 2, "unten"):
        q = g[a + u:b - u].T
        xs = [gutter(q, 0, int(.05 * W), "linker Rand " + row)[1]]
        for j in range(1, n):
            xs += gutter(q, int((j / n - .07) * W), int((j / n + .07) * W), f"Steg {j} in der Reihe {row}")
        xs.append(gutter(q, int(.95 * W), W, "rechter Rand " + row)[0])
        out += [(xs[2 * j] + u, a + u, xs[2 * j + 1] - u, b - u) for j in range(n)]
    return out


def run(P):
    miss, bad = [], []
    for nr, ids in enumerate(pages(P), 1):
        f = find(P, nr)
        if not f:
            miss.append(nr)
            continue
        im = cv2.imread(f)
        try:
            if im is None:
                raise ValueError("Datei nicht lesbar")
            B = [(0, 0, im.shape[1], im.shape[0])] if len(ids) == 1 else boxes(im, len(ids))
        except ValueError as e:
            bad.append(f"Seite {nr}: {e}")
            continue
        for sid, (x0, y0, x1, y1) in zip(ids, B):
            for old in filter(None, [P.image(sid)]):
                os.remove(old)
            cv2.imwrite(P.out("images", f"{sid:02d}.jpg"), im[y0:y1, x0:x1], [1, 95])
        print(f"Seite {nr}: " + ", ".join(f"Szene {s} {b[2] - b[0]}x{b[3] - b[1]}" for s, b in zip(ids, B)))
    if miss:
        print("Es fehlen noch Seiten in pages/:", ", ".join(map(str, miss)))
    if bad:
        raise SystemExit("NICHT geschnitten, erwartete Panelaufteilung nicht gefunden:\n  " + "\n  ".join(bad)
                         + "\nSeite ansehen: Stimmt die Zahl der Panels, sind die Stege hell, gerade und leer?")
