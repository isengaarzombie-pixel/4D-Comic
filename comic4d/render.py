"""Bild: Kameraflug ueber die Comicwand, Sprechblasen, Seitenexport."""
import bisect, math, os, random, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import cover
from .core import AR, SRC_H, SRC_W
from .layout import layout

cv2.setNumThreads(1)
VW, VH, FPS = 1920, 1080, 30
DEPTH = 2300.
FONTS = os.path.join(os.path.dirname(__file__), "fonts")
LOUD, TALK, SOFT = "Bangers.ttf", "ComicNeue-Bold.ttf", "ComicNeue-BoldItalic.ttf"
clamp = lambda v, a, b: max(a, min(b, v))


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), max(6, int(size)))


def smooth(t):
    t = clamp(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def quad(H, x, y, w, h):
    d = H @ np.array([[x, y, 1], [x + w, y, 1], [x + w, y + h, 1], [x, y + h, 1]]).T
    return (d[:2] / d[2]).T


def shift(x, y):
    return np.array([[1., 0, -x], [0, 1, -y], [0, 0, 1]])


def warp(f, im, M, d):
    x0, y0 = np.floor(d.min(0)).astype(int) - 1
    x1, y1 = np.ceil(d.max(0)).astype(int) + 1
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, VW), min(y1, VH)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    r = np.ascontiguousarray(f[y0:y1, x0:x1])
    cv2.warpPerspective(im, shift(x0, y0) @ M, (x1 - x0, y1 - y0), dst=r, flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_TRANSPARENT)
    f[y0:y1, x0:x1] = r


class Renderer:
    def __init__(self, P, timed=True):
        self.P = P
        self.PG, self.grid, self.O, self.wall = layout(P)
        self.balloons = {s["id"]: [(j, l["balloon"]) for j, l in enumerate(s["lines"]) if l.get("balloon")]
                         for s in P.scenes}
        self.crops = {n: self._crop(n) for n in self.O}
        self.tex, self.lru = {}, []
        self._surfaces()
        if timed:
            S = P.load("schedule.json")
            self.pan, self.T = S["pan"], S["T"]
            self.intro, self.end = self.pan[0]["t"], self.pan[-1]["end"]
            self.starts = [p["t"] for p in self.pan]
            c = cover.spec(P)
            self.cover = cover.Intro(c["path"], c["corners"]) if c else None
            self._camera()
            self.over = {}
            for p in self.pan:
                self.over[p["n"]] = [[p["lines"][j][1] - .10, b, None] for j, b in self.balloons[p["n"]]]
            t0 = {p["n"]: (p["t"] + p["tr"] * .15, 1.3 if p["tr"] else .01) for p in self.pan}
            t0[self.pan[0]["n"]] = (-9, 1.3)
            self.lit_at, self.lit_panel = [min(t0[x] for x in g) for g in self.PG], t0
            self.shakes = [x for p in self.pan for x in p["shake"]]
            self.t1 = self._title(P.d.get("title", ""), 250)
            self.t2 = self._title(P.d.get("end_text", "ENDE"), 250)

    # ------------------------------------------------------------ Bildausschnitt
    def size(self, n):
        """Arbeitsgroesse des Szenenbilds: gleiche Flaeche wie 2720x1530, Seitenverhaeltnis des Panels."""
        S = self.__dict__.setdefault("sizes", {})
        if n not in S:
            p, o = self.P.image(n), getattr(self, "O", {}).get(n)
            if p:
                with Image.open(p) as im:
                    r = im.width / im.height
            else:
                r = o["w"] / o["h"] if o else 1 / AR
            k = math.sqrt(SRC_W * SRC_H)
            S[n] = (SRC_W, SRC_H) if abs(r * AR - 1) < .01 else (round(k * math.sqrt(r)), round(k / math.sqrt(r)))
        return S[n]

    def cam(self, n):
        c = self.P.by_id[n].get("camera")
        if c is None:                                     # hohe Panels abschwenken, breite entlangfahren
            r = self.O[n]["w"] / self.O[n]["h"] * AR
            if r < .8:
                return [.5, .25], [.5, .75], [min(1.5, 1 / r)] * 2
            if r > 1.25:
                return [.25, .5], [.75, .5], [min(1.5, r)] * 2
            c = {}
        a = c.get("from", [.5, .5])
        return a, c.get("to", a), c.get("zoom", [1, 1.06])

    def _crop(self, n):
        o, s = self.O[n], self.P.by_id[n]
        SW, SH = self.size(n)
        l, t, r, b = s.get("trim", [0, 0, 0, 0])         # Rand des Bildes wegschneiden (Anteile)
        x0, y0, x1, y1 = max(4, l * SW), max(4, t * SH), SW - max(4, r * SW), SH - max(4, b * SH)
        w, h, a = x1 - x0, y1 - y0, o["w"] / o["h"]
        cw, ch = (h * a, h) if w / h > a else (w, w / a)
        f0, f1, _ = self.cam(n)
        mx, my = (f0[0] + f1[0]) / 2 * SW, (.46 if ch < h - 1 else .5) * SH
        B = self.balloons[n]
        if B:       # Sprecher und Blasen muessen im Ausschnitt bleiben
            lo, hi = [], []
            for _, q in B:
                lo.append(q["x"] - q.get("w", .25) / 2)
                hi.append(q["x"] + q.get("w", .25) / 2)
                if q.get("tail"):
                    lo.append(q["tail"][0])
                    hi.append(q["tail"][0])
            mx = (min(lo) + max(hi)) / 2 * SW
        return clamp(mx - cw / 2, x0, x1 - cw), clamp(my - ch / 2, y0, y1 - ch), cw, ch

    def _world(self, n, u, v):
        o, (x, y, w, h), (SW, SH) = self.O[n], self.crops[n], self.size(n)
        return o["x"] + (u * SW - x) / w * o["w"], o["y"] + (v * SH - y) / h * o["h"]

    # ------------------------------------------------------------ Kamera
    @staticmethod
    def pose(x, y, z, tx, ty, ro):
        return np.array([x, y, math.log(z), tx, ty, ro], float)

    def _camera(self):
        self.keys, self.maxz = [], {}
        for i, p in enumerate(self.pan):
            n = p["n"]
            o = self.O[n]
            a, b, z = self.cam(n)
            z = [1., min(z[1], 1.05)] if self.balloons[n] else z
            fit = min(.965 / o["w"], .965 * AR / o["h"])
            r = []
            for (u, v), k in ((a, z[0]), (b, z[1])):
                zz, m = fit * k, .02 / fit
                X, Y = self._world(n, u, v)
                vw, vh = 1 / zz, AR / zz
                lx = (o["x"] - m + vw / 2, o["x"] + o["w"] + m - vw / 2)
                ly = (o["y"] - m + vh / 2, o["y"] + o["h"] + m - vh / 2)
                X = clamp(X, *lx) if lx[0] < lx[1] else o["x"] + o["w"] / 2
                Y = clamp(Y, *ly) if ly[0] < ly[1] else o["y"] + o["h"] / 2
                r.append((X, Y, zz))
            s = 1 if i % 2 else -1
            self.keys.append((self.pose(*r[0], .5 * s, .9 * s, 0), self.pose(*r[1], -.3 * s, -.7 * s, 0)))
            self.maxz[n] = max(r[0][2], r[1][2])
        w = self.wall
        self.over_a = self.pose(w["cx"], w["cy"], w["zoom"] * 1.09, 6, -5, -1.2)
        self.over_b = self.pose(w["cx"] - .35, w["cy"] - .35, w["zoom"] * 1.26, 2.5, -2.5, -.4)
        if self.cover:                                   # hinter dem Umschlag liegt gleich die erste Seite
            o = self.O[self.pan[0]["n"]]
            self.over_a = self.over_b = self.pose(o["x"] + o["w"] / 2, o["y"] + o["h"] / 2, .34 / o["w"], 3, -4, -1.)
        self.over_z = self.pose(w["cx"], w["cy"], w["zoom"] * 1.1, 3, 4, .6)

    def view(self, t):
        if t < self.intro:
            u = t / self.intro
            q = self.over_a + (self.over_b - self.over_a) * u
            a = cover.OPEN / self.intro if self.cover else .5
            if u > a:
                q = q + (self.keys[0][0] - q) * smooth((u - a) / (1 - a))
        elif t >= self.end:
            u = (t - self.end - .9) / (self.T - self.end - .9)
            q = self.keys[-1][1] + (self.over_z - self.keys[-1][1]) * smooth(max(0, u) / .95)
        else:
            i = bisect.bisect_right(self.starts, t) - 1
            p, (A, E) = self.pan[i], self.keys[i]
            d, tr = t - p["t"], p["tr"]
            u = clamp((d - tr * .55) / (p["end"] - p["t"] - tr * .55), 0, 1)
            q = A + (E - A) * (.25 * u + .75 * (.5 - .5 * math.cos(math.pi * u)))
            if d < tr:                       # ruhiger Gleitflug zum naechsten Bild
                e, pr = smooth(d / tr), self.keys[i - 1][1]
                q = pr + (q - pr) * e
                dist, dip = math.hypot(*(A[:2] - pr[:2])), math.sin(math.pi * e) ** 2
                q[2] -= dip * (1.15 if p["act"] else min(.34, .30 * dist))
                q[4] += dip * clamp((A[0] - pr[0]) * 2.2, -2.2, 2.2)
        q = q.copy()
        zz = math.exp(q[2])
        q[0] += .0012 * math.sin(t * .55) / zz
        q[1] += .0010 * math.sin(t * .43 + 2) / zz
        return q

    def homography(self, q, t):
        X, Y, lz, tx, ty, ro = q
        s = VW * math.exp(lz)
        a, b, c = map(math.radians, (tx, ty, ro))
        Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        R = Ry @ Rx @ Rz
        ox = oy = 0
        for ts, amp in self.shakes:
            d = t - ts
            if 0 <= d < .6:
                k = amp * 11 * math.exp(-d * 6.5)
                ox += k * math.sin(d * 62)
                oy += k * math.cos(d * 71)
        return (np.array([[DEPTH, 0, VW / 2 + ox], [0, DEPTH, VH / 2 + oy], [0, 0, 1.]])
                @ np.column_stack([R[:, 0], R[:, 1], [0, 0, DEPTH]])
                @ np.array([[s, 0, -X * s], [0, s, -Y * s], [0, 0, 1.]]))

    # ------------------------------------------------------------ Bilder
    def source(self, n):
        (SW, SH), p = self.size(n), self.P.image(n)
        im = cv2.imread(p) if p else None
        if im is None:
            im = np.full((SH, SW, 3), 60, np.uint8)
            cv2.putText(im, f"Bild {n} fehlt", (SW // 5, SH // 2), 0, SW / 700, (200, 200, 200), 9, cv2.LINE_AA)
        h, w = im.shape[:2]
        if im.shape[1] != SW or im.shape[0] != SH:
            im = cv2.resize(im, (SW, SH), interpolation=cv2.INTER_AREA if im.shape[1] > SW else cv2.INTER_CUBIC)
        for g in self.P.by_id[n].get("signs", []):   # Schrift, die das Bildmodell nicht sauber kann
            fs, rot = g["h"] * SH, g.get("rot", 0)
            f = font(LOUD, fs)
            L = Image.new("L", (int(f.getlength(g["text"])) + 60, int(fs * 1.8)), 0)
            ImageDraw.Draw(L).text((L.width / 2, fs * .9), g["text"], font=f, fill=255, anchor="mm")
            L = np.array(L.rotate(-rot, expand=True, resample=Image.BICUBIC))
            X, Y = int(g["x"] * SW - L.shape[1] / 2), int(g["y"] * SH - L.shape[0] / 2)
            X, Y = clamp(X, 0, SW - L.shape[1]), clamp(Y, 0, SH - L.shape[0])
            r = im[Y:Y + L.shape[0], X:X + L.shape[1]]
            a = (L / 255. * .9)[..., None]
            r[:] = (r * (1 - a) + np.array(g.get("color", [42, 30, 18])[::-1]) * a).astype(np.uint8)
        return im

    def texture(self, n, level):
        if (n, level) in self.tex:
            if level == 0:
                self.lru.remove(n)
                self.lru.append(n)
            return self.tex[n, level]
        x, y, w, h = self.crops[n]
        tw = int(min(w, self.O[n]["w"] * self.maxz[n] * VW * 1.12))
        c = cv2.resize(self.source(n)[int(y):int(y + h), int(x):int(x + w)], (tw, int(round(tw * h / w))),
                       interpolation=cv2.INTER_AREA)
        c = cv2.addWeighted(c, 1.22, cv2.GaussianBlur(c, (0, 0), 1.3), -.22, 0)
        cv2.rectangle(c, (0, 0), (c.shape[1] - 1, c.shape[0] - 1), (8, 8, 10), max(3, int(tw * .0024)) * 2 - 1)
        while len(self.lru) >= 5:
            self.tex.pop((self.lru.pop(0), 0))
        self.tex[n, 0] = c
        self.lru.append(n)
        if (n, 1) not in self.tex:
            k = c
            for j in (1, 2, 3):
                k = cv2.resize(k, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
                self.tex[n, j] = k
        return self.tex[n, level]

    # ------------------------------------------------------------ Sprechblasen
    @staticmethod
    def wrap(text, f, mw):
        L, c = [], ""
        for w in text.split():
            q = (c + " " + w).strip()
            if c and f.getlength(q) > mw:
                L.append(c)
                c = w
            else:
                c = q
        return L + [c]

    def balloon(self, n, b, box=None, size=None):
        """Blase in Quellbild-Pixeln. Liefert Farbe, Alpha, linke obere Ecke, Ankerpunkt."""
        SW, SH = (box[2], box[3]) if box else self.size(n)       # box: anderes Format, z. B. Shorts
        x0, y0, cw, ch = box or self.crops[n]
        st, k = b.get("style", "normal"), 2
        fs = (size or (.034 if st == "shout" else .0212)) * (cw if box else cw * clamp(ch / cw / AR, 1, 4))
        f = font({"shout": LOUD, "whisper": SOFT}.get(st, TALK), fs)
        mw = b.get("w", .25) * SW * .74
        L = self.wrap(b["text"], f, mw)
        for q in np.arange(mw, mw * .55, -mw * .04):       # Zeilen ausgewogen umbrechen
            M = self.wrap(b["text"], f, q)
            if len(M) != len(L):
                break
            L = M
        lh, tw = fs * 1.12, max(f.getlength(l) for l in L)
        th = lh * len(L)
        rx, ry = tw / 2 * 1.22 + fs * .75, th / 2 * 1.28 + fs * .62
        if len(L) == 1:
            rx, ry = tw / 2 + fs * 1.1, fs * 1.05
        m = .012 * cw
        CX = clamp(b["x"] * SW, x0 + rx + m, x0 + cw - rx - m)
        CY = clamp(b["y"] * SH, y0 + ry + m, y0 + ch - ry - m)
        pts = []
        for i in range(220):
            a = 2 * math.pi * i / 220
            ca, sa = math.cos(a), math.sin(a)
            r, w = (abs(ca) ** 2.5 + abs(sa) ** 2.5) ** (-1 / 2.5), 1.
            if st == "creature":
                w = 1 + .022 * math.sin(a * 11) + .012 * math.sin(a * 17 + 1)
            elif st == "phone":
                w = 1.05 + .05 * (1 if (i // 5) % 2 else -.4)
            elif st == "shout":
                w = 1.10 + (.16 if (i // 6) % 2 else -.02) + .05 * math.sin(i * 1.7)
            pts.append((CX + rx * r * ca * w, CY + ry * r * sa * w))
        tail, tip = None, b.get("tail")
        if tip:
            back = .93 if st == "phone" else .8            # Spitze endet kurz vor dem Mund
            tx, ty = CX + (tip[0] * SW - CX) * back, CY + (tip[1] * SH - CY) * back
            d = math.hypot(tx - CX, ty - CY) + 1e-6
            ux, uy, w = (tx - CX) / d, (ty - CY) / d, min(rx, ry) * .36
            at = lambda s, o: (CX + (tx - CX) * s - uy * o, CY + (ty - CY) * s + ux * o)
            tail = [at(0, w), (tx, ty), at(0, -w)]
            if st == "phone":                              # Blitz: Stimme aus Hoerer, Radio, Band
                tail = [at(0, w), at(.66, w * .55), at(.62, 0), (tx, ty), at(.70, -w * .55), at(.74, 0), at(0, -w)]
        al, pad = pts + (tail or []), fs * .5
        ax, ay = min(q[0] for q in al) - pad, min(q[1] for q in al) - pad
        W = int(max(q[0] for q in al) + pad - ax)
        Hh = int(max(q[1] for q in al) + pad - ay)
        fill, ink, edge = (250, 248, 240), (16, 14, 18), (16, 14, 18)
        if st == "creature":
            fill, ink, edge = (22, 17, 24), (236, 226, 205), (196, 30, 36)
        if st == "shout":
            fill, ink = (255, 226, 60), (150, 8, 14)
        im = Image.new("RGBA", (W * k, Hh * k), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        shapes = [[((x - ax) * k, (y - ay) * k) for x, y in q] for q in ((tail, pts) if tail else (pts,))]
        for q in shapes:
            d.line(q + q[:2], fill=edge + (255,), width=int(fs * .23 * k), joint="curve")
        for q in shapes:
            d.polygon(q, fill=fill + (255,))
        im = im.resize((W, Hh), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for i, l in enumerate(L):
            d.text((CX - ax, CY - ay - th / 2 + lh * (i + .5)), l, font=f, fill=ink + (255,), anchor="mm")
        a = np.array(im)
        return a[..., :3][..., ::-1].copy(), a[..., 3].copy(), ax, ay, (tip[0] * SW, tip[1] * SH) if tip else (CX, CY)

    def draw_balloons(self, f, n, H, t):
        o = self.O[n]
        x0, y0, cw, _ = self.crops[n]
        k = o["w"] / cw
        for e in self.over.get(n, []):
            d = t - e[0]
            if d < 0:
                continue
            if e[2] is None:
                c, a, ax, ay, tip = self.balloon(n, e[1])
                r = min(1, VW * self.maxz[n] * k * 1.1)
                p = cv2.merge([c, a]).astype(np.float32)
                p[..., :3] *= p[..., 3:] / 255
                p = cv2.resize(p, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
                e[2] = (p.clip(0, 255).astype(np.uint8), r, ax, ay, tip)
            p, r, ax, ay, tip = e[2]
            s = .82 + .18 * (1 - (1 - min(1, d / .28)) ** 3)       # weich aufklappen, wenn der Satz beginnt
            M = (H @ np.array([[k, 0, o["x"] - x0 * k], [0, k, o["y"] - y0 * k], [0, 0, 1]])
                 @ np.array([[s, 0, tip[0] * (1 - s)], [0, s, tip[1] * (1 - s)], [0, 0, 1]])
                 @ np.array([[1 / r, 0, ax], [0, 1 / r, ay], [0, 0, 1]]))
            q = quad(M, 0, 0, p.shape[1], p.shape[0])
            X0, Y0 = max(0, int(q[:, 0].min()) - 1), max(0, int(q[:, 1].min()) - 1)
            X1, Y1 = min(VW, int(q[:, 0].max()) + 2), min(VH, int(q[:, 1].max()) + 2)
            if X1 - X0 < 3 or Y1 - Y0 < 3:
                continue
            g = cv2.warpPerspective(p, shift(X0, Y0) @ M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR)
            if d < .16:
                g = cv2.convertScaleAbs(g, alpha=d / .16)
            a = 255 - g[..., 3]
            f[Y0:Y1, X0:X1] = cv2.add(cv2.multiply(f[Y0:Y1, X0:X1], cv2.merge([a, a, a]), scale=1 / 255), g[..., :3])

    # ------------------------------------------------------------ Flaechen, Titel, Einzelbild
    def _surfaces(self):
        rs, rnd = np.random.RandomState(1), random.Random(5)
        w = cv2.resize(rs.randint(16, 40, (34, 56)).astype(np.uint8), (1400, 900), interpolation=cv2.INTER_CUBIC)
        w = cv2.add(w, rs.randint(0, 7, w.shape).astype(np.uint8))
        self.wallpaper = cv2.merge([w, cv2.convertScaleAbs(w, alpha=.86), cv2.convertScaleAbs(w, alpha=.95)])
        p = cv2.resize(rs.randint(206, 232, (18, 32)).astype(np.uint8), (960, 540), interpolation=cv2.INTER_CUBIC)
        p = cv2.add(p, rs.randint(0, 6, p.shape).astype(np.uint8))
        self.paper = cv2.merge([cv2.convertScaleAbs(p, alpha=.80), cv2.convertScaleAbs(p, alpha=.93), p])
        self.dark = cv2.convertScaleAbs(self.paper, alpha=.16)
        yy, xx = np.mgrid[0:VH, 0:VW].astype(np.float32)
        r2 = ((xx - VW / 2) / (VW / 2)) ** 2 * .55 + ((yy - VH / 2) / (VH / 2)) ** 2 * .45
        self.vignette = cv2.merge([np.clip(255 * (1 - .30 * np.clip(r2 - .40, 0, 1) ** 1.25), 0, 255).astype(np.uint8)] * 3)
        self.motes = []
        for _ in range(18):
            r = rnd.randint(3, 7)
            g = np.zeros((4 * r + 1, 4 * r + 1), np.float32)
            cv2.circle(g, (2 * r, 2 * r), r, 1, -1, cv2.LINE_AA)
            self.motes.append((rnd.random(), rnd.random(), rnd.uniform(.4, 1.2), rnd.random() * 6,
                               cv2.GaussianBlur(g, (0, 0), r * .55)))

    @staticmethod
    def _title(s, size):
        im = Image.new("L", (VW, VH), 0)
        if s:
            sp = 16
            while True:
                f = font(LOUD, size)
                w = sum(f.getlength(c) for c in s) + sp * (len(s) - 1)
                if w < VW * .9 or size < 60:
                    break
                size -= 10
            d, x = ImageDraw.Draw(im), VW / 2 - w / 2
            for c in s:
                d.text((x, 530), c, font=f, fill=255, anchor="lm")
                x += f.getlength(c) + sp
        a = np.array(im)
        return a, cv2.convertScaleAbs(cv2.GaussianBlur(cv2.dilate(a, np.ones((25, 25))), (0, 0), 22), alpha=.93)

    def _put(self, f, ti, a):
        m, g = ti
        f = cv2.addWeighted(f, 1 - a, cv2.multiply(f, cv2.merge([255 - g] * 3), scale=1 / 255), a, 0)
        k = cv2.convertScaleAbs(cv2.merge([m] * 3), alpha=a)
        col = np.full_like(f, self.P.d.get("title_color", [255, 205, 70])[::-1])
        return cv2.add(cv2.multiply(f, 255 - k, scale=1 / 255), cv2.multiply(col, k, scale=1 / 255))

    def frame(self, n):
        t = n / FPS
        if self.cover and t < cover.CLEAR:
            return self.cover.frame(t, self.wall_frame(t) if t >= cover.OPEN else None)
        return self.wall_frame(t)

    def wall_frame(self, t):
        q = self.view(t)
        H, zz = self.homography(q, t), math.exp(q[2])
        f = cv2.warpPerspective(self.wallpaper, H @ np.array([[1 / 170, 0, -1.2], [0, 1 / 170, -1.], [0, 0, 1]]),
                                (VW, VH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        hidden = lambda d: d[:, 0].max() < 0 or d[:, 1].max() < 0 or d[:, 0].min() > VW or d[:, 1].min() > VH
        poly = lambda d, c: cv2.fillPoly(f, [(d * 16).round().astype(np.int32)], c, cv2.LINE_AA, 4)
        vis = []
        for i, (X, Y) in enumerate(self.grid):
            d = quad(H, X, Y, 1, AR)
            if hidden(d):
                continue
            lit = smooth((t - self.lit_at[i][0]) / self.lit_at[i][1])      # Seiten bleiben dunkel, bis sie an der Reihe sind
            poly(d + [16 * zz, 20 * zz], (5, 4, 5))
            poly(d, tuple(int(c * (.16 + .84 * lit)) for c in (172, 200, 214)))
            pap = self.paper if lit >= 1 else self.dark if lit <= 0 else cv2.convertScaleAbs(self.paper, alpha=.16 + .84 * lit)
            warp(f, pap, H @ np.array([[1 / 960, 0, X], [0, 1 / 960, Y], [0, 0, 1]]), d)
            vis += [(k, lit) for k in self.PG[i]]
        for k, lit in vis:
            o = self.O[k]
            d = quad(H, o["x"], o["y"], o["w"], o["h"])
            if hidden(d):
                continue
            poly(quad(H, o["x"] - .001, o["y"] - .001, o["w"] + .002, o["h"] + .002), (8, 8, 10))
            if lit <= 0:
                continue
            a, dur = self.lit_panel[k]                     # leere Felder, bis die Szene an der Reihe ist
            own = smooth((t - a) / dur)
            blank = tuple(int(c * lit) for c in (128, 152, 164))
            if own <= 0:
                poly(d, blank)
                continue
            r = np.hypot(*(d[1] - d[0])) / (o["w"] * self.maxz[k] * VW * 1.12)
            im = self.texture(k, 0 if r > .52 else 1 if r > .26 else 2 if r > .13 else 3)
            if own < 1:
                im = cv2.addWeighted(im, own * lit, np.full_like(im, blank), 1 - own, 0)
            elif lit < 1:
                im = cv2.convertScaleAbs(im, alpha=lit)
            warp(f, im, H @ np.array([[o["w"] / im.shape[1], 0, o["x"]], [0, o["h"] / im.shape[0], o["y"]], [0, 0, 1]]), d)
            self.draw_balloons(f, k, H, t)
        f = cv2.multiply(f, self.vignette, scale=1 / 255)
        for a, b, sp, ph, g in self.motes:
            x = int(((a + t * .005 * sp - q[0] * .3 * sp) % 1.1 - .05) * VW)
            y = int(((b - t * .003 * sp - q[1] * .3 * sp + .01 * math.sin(t * .5 + ph)) % 1.1 - .05) * VH)
            h = len(g)
            if 0 <= x < VW - h and 0 <= y < VH - h:
                al = 20 * (.6 + .4 * math.sin(t * .7 + ph))
                f[y:y + h, x:x + h] = cv2.add(f[y:y + h, x:x + h], cv2.merge([(g * al * c).astype(np.uint8) for c in (.7, .88, 1)]))
        a = clamp((t - .35) / .6, 0, 1) * clamp((3.6 - t) / .6, 0, 1)
        if a > 0 and not self.cover:             # mit Startbild steht der Titel schon auf dem Heft
            f = self._put(f, self.t1, a)
        if t > self.end + 3.4:
            f = self._put(f, self.t2, min(1, (t - self.end - 3.4) / .9))
        fade = min(1, 1 if self.cover else t / .7, (self.T - t) / 1.2)
        if t >= self.end:                                  # harter Schnitt auf Schwarz, dann Rueckflug
            fade = min(fade, clamp((t - self.end - .9) / 1.0, 0, 1))
        return cv2.convertScaleAbs(f, alpha=max(0, fade)) if fade < 1 else f

    def page(self, i, k=3840):
        """Fertige Comicseite mit allen Sprechblasen."""
        X, Y = self.grid[i]
        c = cv2.resize(self.paper, (k, int(k * AR)), interpolation=cv2.INTER_CUBIC)
        for n in self.PG[i]:
            o, (x, y, w, h) = self.O[n], self.crops[n]
            px, py, W, H = [int(v * k) for v in (o["x"] - X, o["y"] - Y, o["w"], o["h"])]
            im = cv2.resize(self.source(n)[int(y):int(y + h), int(x):int(x + w)], (W, H),
                            interpolation=cv2.INTER_AREA if W < w else cv2.INTER_CUBIC)
            cv2.rectangle(c, (px - 9, py - 9), (px + W + 8, py + H + 8), (8, 8, 10), -1)
            c[py:py + H, px:px + W] = im
            for _, b in self.balloons[n]:
                col, a, ax, ay, _ = self.balloon(n, b)
                r = o["w"] / w * k
                col = cv2.resize(col, None, fx=r, fy=r, interpolation=cv2.INTER_AREA if r < 1 else cv2.INTER_CUBIC)
                a = cv2.resize(a, col.shape[1::-1], interpolation=cv2.INTER_LINEAR)[..., None] / 255.
                bx, by = int(px + (ax - x) * r), int(py + (ay - y) * r)
                x1, y1 = max(bx, 0), max(by, 0)
                x2, y2 = min(bx + a.shape[1], k), min(by + a.shape[0], c.shape[0])
                s = np.s_[y1 - by:y2 - by, x1 - bx:x2 - bx]
                c[y1:y2, x1:x2] = (c[y1:y2, x1:x2] * (1 - a[s]) + col[s] * a[s]).astype(np.uint8)
        return c


# ---------------------------------------------------------------- Befehle
def sheet(P):
    """Kontrollboegen: jede Szene kurz vor ihrem Ende."""
    R = Renderer(P)
    fr = []
    for p in R.pan:
        im = cv2.resize(R.frame(int((p["end"] - .4) * FPS)), (640, 360), interpolation=cv2.INTER_AREA)
        cv2.putText(im, str(p["n"]), (8, 30), 0, 1, (0, 0, 0), 6, cv2.LINE_AA)
        cv2.putText(im, str(p["n"]), (8, 30), 0, 1, (255, 255, 255), 2, cv2.LINE_AA)
        fr.append(im)
    for i in range(0, len(fr), 12):
        q = fr[i:i + 12] + [np.zeros((360, 640, 3), np.uint8)] * (12 - len(fr[i:i + 12]))
        p = P.out("work", "sheets", f"sheet_{i // 12 + 1:02d}.jpg")
        cv2.imwrite(p, np.vstack([np.hstack(q[j:j + 3]) for j in range(0, 12, 3)]))
        print(p)


def stills(P, times):
    R = Renderer(P)
    for t in times:
        p = P.out("work", "stills", f"{t:07.2f}.jpg")
        cv2.imwrite(p, R.frame(int(t * FPS)), [1, 92])
        print(p)


def pages(P):
    R, L = Renderer(P, timed=False), []
    for i in range(len(R.grid)):
        c = R.page(i)
        cv2.imwrite(P.out("out", "pages", f"page_{i + 1:02d}.jpg"), c, [1, 93])
        L.append(Image.fromarray(cv2.cvtColor(cv2.resize(c, (1920, 1080), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)))
    L[0].save(P.out("out", P.d["slug"] + "_comic.pdf"), save_all=True, append_images=L[1:], quality=88, resolution=130)
    print(len(L), "Seiten und PDF in out/")


def part(P, a, b, path):
    R = Renderer(P)
    e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", str(FPS),
                          "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", str(P.d.get("crf", 20)), "-g", "60", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-colorspace", "bt709", "-threads", "1", path], stdin=subprocess.PIPE)
    for n in range(a, b):
        e.stdin.write(cv2.cvtColor(R.frame(n), cv2.COLOR_BGR2RGB).tobytes())
        if n % 900 == 0:
            print(f"Bild {n}/{b}", flush=True)
    e.stdin.close()
    if e.wait():
        raise SystemExit("ffmpeg ist fehlgeschlagen")


def video(P):
    """In Teilen auf allen Kernen rechnen, dann mit dem Master-Ton verbinden. Ohne Untertitelspur."""
    N = int(P.load("schedule.json")["T"] * FPS)
    k = max(1, min(8, os.cpu_count() or 1))
    cuts = [N * i // k // 60 * 60 for i in range(k)] + [N]
    files = [P.out("work", f"part_{i}.mp4") for i in range(k)]
    jobs = [subprocess.Popen([sys.executable, "-m", "comic4d", "part", P.root, str(a), str(b), f])
            for a, b, f in zip(cuts, cuts[1:], files)]
    if any([j.wait() for j in jobs]):
        raise SystemExit("Rendern fehlgeschlagen")
    lst = P.out("work", "parts.txt")
    with open(lst, "w") as h:
        h.writelines(f"file '{f}'\n" for f in files)
    out = P.out("out", P.d["slug"] + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", P.path("work", "master.m4a"),
                    "-map", "0:v", "-map", "1:a", "-c", "copy", "-sn", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out)
