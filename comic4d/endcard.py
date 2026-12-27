"""Schluss jedes Shorts: Das Bild schrumpft in ein gezeichnetes Handy, unten steht der verlinkte Titel mit
einem Dreieck davor, ein Finger tippt darauf, und der ganze Film oeffnet sich."""
import math
import cv2, numpy as np
from PIL import Image, ImageDraw
from .render import FPS, LOUD, TALK, clamp, font, smooth

W, H = 1080, 1920
SW_, SH_ = 660, 1172                 # Displayflaeche des Handys
CX, CY = W // 2, 960                 # Mitte des Handys, darunter bleibt Platz fuer den echten Link
ROW = (22, 1042, 616, 104)           # Titelzeile im Display: x, y, Breite, Hoehe
INK, GOLD, SKIN = (16, 14, 18), (255, 205, 70), (238, 184, 146)


def ease_back(t):
    t = clamp(t, 0, 1) - 1
    return 1 + 2.2 * t ** 3 + 1.2 * t ** 2


def paste(f, im, x, y, alpha=1.):
    """RGBA-Bild (bereits BGR sortiert) auf den Rahmen legen."""
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(f.shape[1], x + im.shape[1]), min(f.shape[0], y + im.shape[0])
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    s = im[y0 - y:y1 - y, x0 - x:x1 - x]
    a = cv2.convertScaleAbs(s[..., 3], alpha=alpha)
    a3, b3 = cv2.merge([a] * 3), cv2.merge([255 - a] * 3)
    f[y0:y1, x0:x1] = cv2.add(cv2.multiply(f[y0:y1, x0:x1], b3, scale=1 / 255), cv2.multiply(s[..., :3], a3, scale=1 / 255))


def layer(w, h, draw, k=3):
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), k)
    return cv2.cvtColor(np.array(im.resize((w, h), Image.LANCZOS)), cv2.COLOR_RGBA2BGRA)


def fit(text, name, size, width):
    while size > 20 and font(name, size).getlength(text) > width:
        size -= 2
    return size


class Card:
    def __init__(self, last, film, cfg, t0, tap):
        """last: letztes Bild der Geschichte, film: Querbild fuer den Langfilm, tap: Sekunde des Antippens."""
        self.last, self.t0, self.tap, self.cfg = last, t0, tap, cfg
        s = cv2.resize(last, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        self.back = cv2.convertScaleAbs(cv2.resize(cv2.GaussianBlur(s, (0, 0), 9), (W, H), interpolation=cv2.INTER_CUBIC), alpha=.34)
        h = int(SW_ * H / W)
        self.small = cv2.resize(last, (SW_, h), interpolation=cv2.INTER_AREA)[(h - SH_) // 2:(h - SH_) // 2 + SH_]
        self.film = self._player(film)
        self.body, self.head = self._body(), self._headline()
        self.ui, self.row, self.hot, self.hand = self._ui(), self._row(False), self._row(True), self._hand()
        m = np.zeros((SH_ * 2, SW_ * 2), np.uint8)
        r = 112
        cv2.rectangle(m, (r, 0), (SW_ * 2 - r, SH_ * 2), 255, -1)
        cv2.rectangle(m, (0, r), (SW_ * 2, SH_ * 2 - r), 255, -1)
        for x in (r, SW_ * 2 - r):
            for y in (r, SH_ * 2 - r):
                cv2.circle(m, (x, y), r, 255, -1)
        self.mask = cv2.resize(m, (SW_, SH_), interpolation=cv2.INTER_AREA)

    def _body(self):
        w, h = SW_ + 76, SH_ + 76

        def d(g, k):
            q = lambda *v: [x * k for x in v]
            g.rounded_rectangle(q(w - 14, 300, w - 1, 440), 6 * k, INK + (255,))
            g.rounded_rectangle(q(1, 1, w - 8, h - 1), 92 * k, INK + (255,))
            g.rounded_rectangle(q(10, 10, w - 17, h - 10), 84 * k, (226, 214, 188, 255))
            g.rounded_rectangle(q(22, 22, w - 29, h - 22), 74 * k, INK + (255,))
        return layer(w, h, d)

    def _headline(self):
        L, size = self.cfg["headline"].split("\n"), 106
        size = min(fit(l, LOUD, size, W * .84) for l in L)
        lh = int(size * 1.02)

        def d(g, k):
            f = font(LOUD, size * k)
            for i, l in enumerate(L):
                g.text((W * k / 2, (lh * (i + .5) + 20) * k), l, font=f, fill=GOLD + (255,), anchor="mm",
                       stroke_width=10 * k, stroke_fill=INK + (255,))
        return layer(W, lh * len(L) + 40, d, 2)

    def _ui(self):
        """Schlichte, erfundene Bedienelemente: Herz, Sprechblase, Pfeil, Kanalzeile."""
        def d(g, k):
            for y in range(180 * k):                    # Verlauf, damit die Zeile unten lesbar ist
                g.line([(0, (SH_ - 180) * k + y), (SW_ * k, (SH_ - 180) * k + y)], fill=(0, 0, 0, int(150 * y / 180 / k)))
            x, c = (SW_ - 62) * k, (255, 255, 255, 235)
            y = 640 * k
            g.ellipse([x - 27 * k, y - 24 * k, x + 1 * k, y + 4 * k], fill=c)
            g.ellipse([x - 1 * k, y - 24 * k, x + 27 * k, y + 4 * k], fill=c)
            g.polygon([(x - 25 * k, y - 3 * k), (x + 25 * k, y - 3 * k), (x, y + 27 * k)], fill=c)
            y = 760 * k
            g.rounded_rectangle([x - 27 * k, y - 22 * k, x + 27 * k, y + 16 * k], 12 * k, c)
            g.polygon([(x - 14 * k, y + 12 * k), (x + 4 * k, y + 12 * k), (x - 14 * k, y + 32 * k)], fill=c)
            y = 880 * k
            g.polygon([(x + 28 * k, y), (x + 2 * k, y - 24 * k), (x + 2 * k, y + 24 * k)], fill=c)
            g.line([(x - 24 * k, y + 20 * k), (x - 16 * k, y), (x + 4 * k, y)], fill=c, width=13 * k, joint="curve")
            g.ellipse([30 * k, 966 * k, 90 * k, 1026 * k], fill=GOLD + (255,), outline=INK + (255,), width=4 * k)
            g.rounded_rectangle([108 * k, 984 * k, 330 * k, 1008 * k], 12 * k, (255, 255, 255, 200))
        return layer(SW_, SH_, d, 2)

    def _row(self, hot):
        x, y, w, h = ROW
        t = self.cfg["title"]
        size = fit(t, TALK, 58, w - 180)
        self.spot = 94 + font(TALK, size).getlength(t) + 38    # der Finger tippt neben den Titel, nicht darauf

        def d(g, k):
            g.rounded_rectangle([3 * k, 3 * k, (w - 3) * k, (h - 3) * k], 26 * k, (GOLD if hot else (28, 26, 32)) + (255,),
                                outline=(255, 255, 255, 255), width=4 * k)
            c = (INK if hot else (255, 255, 255)) + (255,)
            m = h / 2
            g.polygon([(30 * k, (m - 25) * k), (30 * k, (m + 25) * k), (73 * k, m * k)], fill=c)
            g.text((94 * k, m * k), t, font=font(TALK, size * k), fill=c, anchor="lm")
        return layer(w, h, d)

    def _player(self, film):
        """Der Langfilm im Handy: Querbild mit Titel, Fortschrittsbalken."""
        s = np.full((SH_, SW_, 3), 14, np.uint8)
        h = int(SW_ * 9 / 16)
        im = cv2.resize(film, (SW_, h), interpolation=cv2.INTER_AREA)
        y0 = 300
        title = self.cfg["title"]
        size = fit(title.upper(), LOUD, 104, SW_ * .84)
        if not self.cfg.get("plain"):                 # auf dem Startbild steht der Titel schon
            paste(im, layer(SW_, 150, lambda g, k: g.text((SW_ * k / 2, 75 * k), title.upper(), font=font(LOUD, size * k),
                  fill=GOLD + (255,), anchor="mm", stroke_width=6 * k, stroke_fill=INK + (255,)), 2), 0, h / 2 - 75)
        s[y0:y0 + h] = im
        cv2.rectangle(s, (0, y0 + h), (SW_, y0 + h + 7), (90, 90, 90), -1)
        for i, (w, c) in enumerate(((470, 215), (330, 120), (560, 60), (520, 60), (380, 60))):
            y = y0 + h + 60 + i * 52
            cv2.rectangle(s, (32, y), (32 + w, y + (26 if i == 0 else 18)), (c,) * 3, -1, cv2.LINE_AA)
        self.bar = y0 + h
        return s

    @staticmethod
    def _hand():
        """Zeigefinger von unten rechts, Spitze bei (60, 40)."""
        def d(g, k):
            def cap(x0, y0, x1, y1, r, c, o=0):
                r += o
                g.line([(x0 * k, y0 * k), (x1 * k, y1 * k)], fill=c, width=int(2 * r * k))
                for x, y in ((x0, y0), (x1, y1)):
                    g.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=c)
            S, I, D = SKIN + (255,), INK + (255,), (206, 142, 108, 255)
            parts = [((250, 380), (330, 520), 92, S), ((210, 330), (285, 330), 84, S), ((60, 40), (178, 280), 35, S),
                     ((150, 390), (215, 420), 33, S)]
            for a, b, r, c in parts:
                cap(*a, *b, r, I, 8)
            for a, b, r, c in parts:
                cap(*a, *b, r, c)
            for a, b in (((262, 232), (238, 318)), ((318, 252), (296, 330)), ((364, 292), (346, 356))):  # gebeugte Finger
                cap(*a, *b, 31, I, 7)
                cap(*a, *b, 31, S)
            cap(150, 390, 205, 412, 30, S)
            g.line([(60 * k, 66 * k), (132 * k, 212 * k)], fill=D, width=5 * k)
            g.rounded_rectangle([44 * k, 14 * k, 80 * k, 50 * k], 16 * k, (252, 226, 204, 255), outline=I, width=4 * k)
            cap(330, 520, 420, 690, 112, I, 9)                 # Aermel
            cap(330, 540, 420, 700, 108, (88, 62, 40, 255))
            g.line([(214 * k, 560 * k), (432 * k, 446 * k)], fill=I, width=9 * k)
        return layer(600, 760, d, 2)

    # ------------------------------------------------------------ Einzelbild
    def frame(self, t):
        u, tap = t - self.t0, self.tap - self.t0
        z = smooth(u / .42)                                   # Vollbild -> Handy
        f = cv2.addWeighted(self.last, 1 - z, self.back, z, 0)
        for i in range(12):                                   # ruhige Comic-Strahlen hinter dem Handy
            a = math.radians(30 * i + 6 * u)
            p = np.array([[CX, CY], [CX + 1900 * math.cos(a), CY + 1900 * math.sin(a)],
                          [CX + 1900 * math.cos(a + .17), CY + 1900 * math.sin(a + .17)]], np.int32)
            if z > .5 and i % 2 == 0:
                x0 = f.copy()
                cv2.fillPoly(x0, [p], (60, 92, 128), cv2.LINE_AA)
                f = cv2.addWeighted(x0, .16 * (2 * z - 1), f, 1 - .16 * (2 * z - 1), 0)
        s = self.small.copy()
        if z >= 1:
            paste(s, self.ui, 0, 0, clamp((u - .42) / .2, 0, 1))
            k = ease_back((u - .62) / .32) if u > .62 else 0
            x, y, w, h = ROW
            if k > 0:
                on = u >= tap
                pulse = 0 if on else .022 * max(0, math.sin((u - .95) * 7.5)) if u > .95 else 0
                r = self.hot if on else self.row
                q = clamp(k * (1 + pulse) * (.95 if on and u < tap + .14 else 1), .05, 1.06)
                r = cv2.resize(r, None, fx=q, fy=q, interpolation=cv2.INTER_LINEAR)
                if not on and pulse > 0:                      # Leuchten um die Zeile
                    g = np.zeros((h + 60, w + 60, 4), np.uint8)
                    cv2.rectangle(g, (26, 26), (w + 34, h + 34), GOLD[::-1] + (255,), -1)
                    paste(s, cv2.GaussianBlur(g, (0, 0), 9), x - 30, y - 30, pulse * 32)
                paste(s, r, x + (w - r.shape[1]) / 2, y + (h - r.shape[0]) / 2)
            o = smooth((u - tap - .22) / .3)                  # der Film schiebt sich hoch
            if o > 0:
                fl, y0 = self.film, int(SH_ * (1 - o))
                s[y0:] = fl[:SH_ - y0]
                if o >= 1:
                    e = 20 + int(26 * (u - tap))
                    cv2.rectangle(s, (0, self.bar), (e, self.bar + 7), GOLD[::-1], -1)
                    cv2.circle(s, (e, self.bar + 3), 9, GOLD[::-1], -1, cv2.LINE_AA)
        bw, bh = self.body.shape[1], self.body.shape[0]
        ph = np.zeros((bh, bw, 4), np.uint8)                  # Handy samt Display als eine Ebene
        ph[:] = self.body
        ox, oy = 35, 38
        m = cv2.merge([self.mask] * 3)
        a = ph[oy:oy + SH_, ox:ox + SW_, :3]
        ph[oy:oy + SH_, ox:ox + SW_, :3] = cv2.add(cv2.multiply(a, 255 - m, scale=1 / 255), cv2.multiply(s, m, scale=1 / 255))
        k0 = H / SH_
        k = k0 + (1 - k0) * z                                 # von bildschirmfuellend auf Handygroesse
        k *= 1 + .012 * math.sin(max(0, u - .42) * 1.6)
        rot = math.radians(-3.2 * math.sin(math.pi * clamp((u - .2) / .9, 0, 1)))
        c, n = math.cos(rot) * k, math.sin(rot) * k
        mx, my = ox + SW_ / 2, oy + SH_ / 2
        cy = H / 2 + (CY - H / 2) * z
        M = np.array([[c, -n, CX - c * mx + n * my], [n, c, cy - n * mx - c * my]])
        pre = ph.astype(np.uint8)
        g = cv2.warpAffine(pre, M, (W, H), flags=cv2.INTER_LINEAR)
        al = g[..., 3]
        f = cv2.add(cv2.multiply(f, cv2.merge([255 - al] * 3), scale=1 / 255), cv2.multiply(g[..., :3], cv2.merge([al] * 3), scale=1 / 255))
        q = clamp((u - .35) / .3, 0, 1)
        if q > 0:
            paste(f, self.head, 0, 112 - 90 * (1 - ease_back(q)), q)
        # Finger: kommt von rechts unten, tippt, zieht sich zurueck
        tx = CX - SW_ / 2 + ROW[0] + self.spot
        ty = CY - SH_ / 2 + ROW[1] + 58
        come, go = smooth((u - (tap - .75)) / .6), smooth((u - tap - .2) / .45)
        if come > 0 and go < 1:
            away = (1 - come) + go
            press = max(0, 1 - abs(u - tap) / .13)
            if 0 <= u - tap < .45:                            # Ring vom Antippen
                e = (u - tap) / .45
                x0 = f.copy()
                cv2.circle(x0, (int(tx), int(ty)), int(24 + 120 * e), (255, 255, 255), 9, cv2.LINE_AA)
                f = cv2.addWeighted(x0, 1 - e, f, e, 0)
            paste(f, self.hand, tx - 60 + 520 * away + 26 * (1 - press) * come, ty - 40 + 760 * away + 34 * (1 - press) * come)
        return f


DEFAULT = {"de": ("DIE KOMPLETTE\nGESCHICHTE", "[calm, low voice, inviting] Die komplette Geschichte ist unten verlinkt. "
                  "Einfach nur auf den Titel klicken.", "Titel"),
           "en": ("THE FULL\nSTORY", "[calm, low voice, inviting] The full story is linked below. Just tap the title.", "title")}


def config(P):
    """Angaben aus project.json (short_end), sonst Vorgaben. short_end: false schaltet den Schluss ab."""
    c = P.d.get("short_end", {})
    if c is False:
        return None
    lang = P.d.get("language", "de")[:2]
    h, t, w = DEFAULT.get(lang, DEFAULT["en"])
    return dict(dict(title=P.d.get("title", "").title() if P.d.get("title", "").isupper() else P.d.get("title", ""),
                     headline=h, text=t, tap=w), **c)
