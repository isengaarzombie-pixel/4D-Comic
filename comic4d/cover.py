"""Startbild: ein altes Comicheft auf einem Tisch. Die Kamera faehrt darauf zu, der Umschlag klappt auf,
und durch die Seite geht der Flug ohne Schnitt in die Comicwand."""
import math
import cv2, numpy as np

W, H = 1920, 1080
OPEN, CLEAR = 2.55, 4.25             # Umschlag beginnt zu klappen, Seite fuellt den Bildschirm


def smooth(t):
    t = max(0., min(1., t))
    return t * t * t * (t * (6 * t - 15) + 10)


def spec(P):
    """cover aus project.json oder None. Pfad relativ zum Projekt."""
    c = P.d.get("cover")
    return dict(c, path=P.path(c.get("image", "images/cover.jpg"))) if c else None


def prompt(P):
    """Bildprompt fuer das Startbild. illustration, mood und Textzeile kommen aus project.json."""
    c = P.d.get("cover") or {}
    who = " ".join(f"{x['name']}: {x['look']}" for x in P.d.get("cast", []) if x["name"].upper() in c.get("illustration", ""))
    words = P.d.get("title", "").upper()
    return (
        "Photorealistic photo, landscape 16:9, camera looking down at a slight angle: a small stack of worn vintage 1950s pulp "
        "comic books lying slightly rotated on an old scratched dark oak table with faint coffee cup rings, warm window light "
        "from the right, soft shadows. The top issue is fully visible in the centre of the picture and fills most of the picture "
        "height, its spine on the left side, yellowed paper, creased corners, small torn edges. Its printed cover: "
        f"{c.get('border', 'mustard yellow')} border. Large masthead across the top in bold hand-lettered red letters fading to "
        f"black at the bottom: \"{c.get('masthead', '4D COMIC')}\". A small round cream price badge \"10¢\" at the upper left below "
        f"the masthead. Below it, in big {c.get('lettering', 'dripping cream-coloured horror')} letters, the title: \"{words}\". "
        f"Cover illustration in the same style as the film: {P.d.get('style', '')} It shows: {c.get('illustration', '')} {who} "
        f"Thin black ornamental frame with {c.get('ornament', 'thorny twigs and small ravens')} in the corners. At the bottom of the "
        f"cover a cream paper strip with typewriter text: \"{c.get('tagline', '')}\". All lettering spelled exactly as given, sharp "
        "and readable, no other text anywhere.")


class Intro:
    def __init__(self, image, corners):
        """corners: Ecken des obersten Hefts als Anteile des Bilds, links oben im Uhrzeigersinn."""
        self.im = cv2.imread(image) if isinstance(image, str) else image
        self.h, self.w = self.im.shape[:2]
        self.q = np.float32([[x * self.w, y * self.h] for x, y in corners])
        tl, tr, br, bl = self.q
        self.pw, self.ph = float(np.linalg.norm(tr - tl)), float(np.linalg.norm(bl - tl))
        k = min(1., 2100 / self.ph)
        self.tw, self.th = int(self.pw * k), int(self.ph * k)
        R = np.float32([[0, 0], [self.tw, 0], [self.tw, self.th], [0, self.th]])
        self.front = cv2.warpPerspective(self.im, cv2.getPerspectiveTransform(self.q, R), (self.tw, self.th), flags=cv2.INTER_AREA)
        rs = np.random.RandomState(4)
        p = cv2.resize(rs.randint(203, 221, (14, 10)).astype(np.uint8), (self.tw, self.th), interpolation=cv2.INTER_CUBIC)
        self.inner = cv2.merge([cv2.convertScaleAbs(p, alpha=.74), cv2.convertScaleAbs(p, alpha=.90), p])
        self.half = cv2.resize(self.im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        self.angle = math.atan2(*(tr - tl)[::-1])

    def view(self, t):
        """Bildpunkt des Fotos -> Bildschirm."""
        c, m = np.array([self.w / 2, self.h / 2]), self.q.mean(0)
        a = min(1., t / OPEN)
        a = .35 * a + .65 * (1 - (1 - a) ** 2)
        w0, w1 = self.w * .995, max(self.w * .80, self.ph * 1.10 * W / H)
        b = smooth((t - OPEN + .1) / (CLEAR - OPEN + .1))
        w2 = min(self.pw * .80, self.ph * .80 * W / H)
        width = math.exp(math.log(w0 + (w1 - w0) * a) * (1 - b) + math.log(w2) * b)
        c = c + (m - c) * (.75 * a + (1 - .75 * a) * b)
        hw, hh = width / 2, width * H / W / 2
        c = np.array([min(max(c[0], hw), self.w - hw), min(max(c[1], hh), self.h - hh)])
        s, r = W / width, -self.angle * b
        co, si = math.cos(r) * s, math.sin(r) * s
        return np.array([[co, -si, W / 2 - co * c[0] + si * c[1]], [si, co, H / 2 - si * c[0] - co * c[1]], [0, 0, 1.]])

    def frame(self, t, wall):
        """wall: fertiges Bild der Comicwand zur selben Zeit (nur noetig, sobald der Umschlag offen ist)."""
        if t >= CLEAR:
            return wall
        M = self.view(t)
        s = math.hypot(M[0, 0], M[1, 0])
        src, k = (self.half, .5) if s < .5 else (self.im, 1.)
        f = cv2.warpAffine(src, (M @ np.diag([1 / k, 1 / k, 1.]))[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        u = (t - OPEN) / 1.25
        if u > 0:
            q = (M @ np.column_stack([self.q, np.ones(4)]).T)[:2].T
            m = np.zeros((H, W), np.uint8)
            cv2.fillPoly(m, [(q * 16).round().astype(np.int32)], 255, cv2.LINE_AA, 4)
            g = cv2.convertScaleAbs(wall, alpha=.55 + .45 * smooth((t - OPEN) / 1.1))
            m3 = cv2.merge([m] * 3)
            f = cv2.add(cv2.multiply(f, 255 - m3, scale=1 / 255), cv2.multiply(g, m3, scale=1 / 255))
            edge = max(2, int(6 * s))
            cv2.polylines(f, [(q * 16).round().astype(np.int32)], True, (150, 186, 206), edge, cv2.LINE_AA, 4)
            a = math.radians(172 * smooth(u))
            if a < math.radians(171):
                self._flap(f, M, a)
        if t < .6:
            f = cv2.convertScaleAbs(f, alpha=t / .6)
        return f

    def _flap(self, f, M, a):
        """Umschlag, um den Heftruecken links gedreht."""
        w, h, d = self.pw, self.ph, self.ph * 2.6
        P = []
        for x, y in ((0, 0), (w, 0), (w, h), (0, h)):
            X, Z = x * math.cos(a), x * math.sin(a)
            bend = .05 * h * math.sin(a) * (x / w)           # Papier biegt sich leicht
            z = d / (d - Z)
            P.append(((X - w / 2) * z + w / 2, (y - h / 2) * z + h / 2 - bend))
        flat = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        A = M @ cv2.getPerspectiveTransform(flat, self.q)
        q = np.column_stack([np.array(P), np.ones(4)]) @ A.T
        q = np.float32(q[:, :2] / q[:, 2:])
        T = np.float32([[0, 0], [self.tw, 0], [self.tw, self.th], [0, self.th]])
        if abs(cv2.contourArea(q)) < 60:
            return
        tex = self.front if a < math.pi / 2 else self.inner
        shade = .42 + .58 * abs(math.cos(a)) if a < math.pi / 2 else .45 + .5 * abs(math.cos(a))
        B = cv2.getPerspectiveTransform(T, q)
        sh = np.zeros((H // 4, W // 4), np.uint8)            # weicher Schatten auf Seite und Tisch
        cv2.fillPoly(sh, [((q + [26, 34]) / 4).round().astype(np.int32)], 150)
        sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 9), (W, H))
        f[:] = cv2.multiply(f, cv2.merge([255 - cv2.convertScaleAbs(sh, alpha=.75 * math.sin(a))] * 3), scale=1 / 255)
        g = cv2.convertScaleAbs(cv2.warpPerspective(tex, B, (W, H), flags=cv2.INTER_LINEAR), alpha=shade)
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [(q * 16).round().astype(np.int32)], 255, cv2.LINE_AA, 4)
        m = cv2.merge([m] * 3)
        f[:] = cv2.add(cv2.multiply(f, 255 - m, scale=1 / 255), cv2.multiply(g, m, scale=1 / 255))
