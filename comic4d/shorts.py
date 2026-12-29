"""Hochkant-Shorts (9:16) aus dem Material des Langfilms: gleiche Bilder, Stimmen, Geraeusche und Musik,
aber eigener Schnitt, eigene Bildausschnitte, eigene Sprechblasen und eigene Mischung."""
import copy, json, os, re, subprocess
import cv2, numpy as np, soundfile as sf
from . import cover, endcard, mix as mixer
from .core import SR, Project, decode, silences
from .render import Renderer, clamp, smooth
from .schedule import scan

W, H, FPS, GUT = 1080, 1920, 30, 14
HALF = (H - GUT) // 2
PANELS = {"full": (0, H), "top": (0, HALF), "bottom": (HALF + GUT, HALF)}
ANCH = re.compile(r"^(start|end|@[^\s+-]+)([+-]\d+(?:\.\d+)?)?$")
clean = lambda z: re.sub(r"[^\w]", "", z).lower()


class Short(Project):
    """Kleines Projekt neben dem grossen. Bilder, Geraeusche und Atmos liest es beim grossen mit."""
    def __init__(self, P, spec):
        self.main, self.spec = P, spec
        self.root = P.path("work", "shorts", spec["slug"])
        self.d = copy.deepcopy(P.d)
        self.d["music"] = [{}]
        self.scenes = [dict(id=i + 1, lines=[copy.deepcopy(P.by_id[b["scene"]]["lines"][b.get("line", 0)])])
                       for i, b in enumerate(spec["beats"])]
        self.end = endcard.config(P)
        if self.end:
            self.scenes.append(dict(id=len(self.scenes) + 1, lines=[dict(who=P.narrator, text=self.end["text"])]))
            self.d["sfx"] = {**self.d.get("sfx", {}), "_tippen": {}, "_wischen": {}}
        self.by_id = {s["id"]: s for s in self.scenes}
        self.narrator = P.narrator

    def path(self, *p):
        if p and p[0] in ("sfx", "beds", "images") and not p[-1].startswith("_"):
            return self.main.path(*p)
        return os.path.join(self.root, *p)


def ui_sounds(S):
    """Zwei kurze Bediengeraeusche fuer den Schluss, hier berechnet statt erzeugt."""
    r, t = np.random.RandomState(3), np.arange(int(.09 * SR)) / SR
    tap = np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 90) + .5 * r.randn(len(t)) * np.exp(-t * 400)
    n = int(.42 * SR)
    x = np.convolve(r.randn(n), np.ones(24) / 24, "same") * np.hanning(n) ** 1.5
    for k, y in (("_tippen", tap), ("_wischen", x)):
        sf.write(S.out("sfx", k + ".wav"), (y / np.abs(y).max() * .7).astype(np.float32), SR)


def find(words, w, start=0):
    """Stelle eines Worts. "Ich#2" meint das zweite Vorkommen."""
    w, _, k = w.partition("#")
    hits = [i for i in range(start, len(words)) if clean(words[i][0]) == clean(w)]
    return hits[int(k or 1) - 1] if len(hits) >= int(k or 1) else None


def check(P):
    E, L = [], P.d.get("shorts", [])
    warn = [] if len(L) == 3 else [f"{len(L)} Shorts geplant, vorgesehen sind drei je Film"]
    if len({s["slug"] for s in L}) != len(L):
        E.append("shorts: slug doppelt")
    for s in L:
        for i, b in enumerate(s["beats"]):
            n = f"Short {s['slug']}, Schritt {i + 1}"
            if b["scene"] not in P.by_id or b.get("line", 0) >= len(P.by_id[b["scene"]]["lines"]):
                E.append(f"{n}: Szene oder Zeile gibt es nicht")
                continue
            if not b.get("shots") and not i:
                E.append(f"{n}: der erste Schritt braucht shots")
            for x in b.get("shots", []) + b.get("sfx", []):
                if not ANCH.match(x.get("at", "start")):
                    E.append(f"{n}: Anker '{x['at']}' ist ungueltig")
                if x.get("panel", "full") not in PANELS:
                    E.append(f"{n}: panel '{x['panel']}' ist ungueltig")
            for x in b.get("sfx", []):
                if x["clip"] not in P.d.get("sfx", {}):
                    E.append(f"{n}: Geraeusch '{x['clip']}' fehlt")
            q = b.get("balloon")
            if q and not (.10 <= q["y"] <= .72):
                warn.append(f"{n}: Blase liegt unter den Bedienfeldern der App (y zwischen 0.10 und 0.72)")
    if L and P.d.get("short_end") is not False and not endcard.config(P)["title"]:
        E.append("short_end: title fehlt (Titel des Langfilms, wie er unter dem Short steht)")
    return E, warn


def cut_voice(S):
    """Genau die gewuenschten Worte aus der Aufnahme schneiden, auf Sprechpausen gerastet."""
    P, words, out = S.main, S.main.load("word_times.json"), []
    for i, b in enumerate(S.spec["beats"]):
        key = f"{b['scene']}_{b.get('line', 0)}"
        x, _ = sf.read(P.path("audio", "seg", key + ".wav"), dtype="float32")
        w, a, e = words.get(key, []), 0., len(x) / SR
        R = silences(x, min_len=.08)[0]
        i0, i1 = 0, len(w) - 1
        if b.get("from"):
            i0 = find(w, b["from"])
        if b.get("to") and i0 is not None:
            i1 = find(w, b["to"], i0)
        if i0 is None or i1 is None:
            raise SystemExit(f"Short {S.spec['slug']}: '{b.get('from')}' bis '{b.get('to')}' nicht in Zeile {key} gefunden")
        near = lambda t: min(R, key=lambda r: 0 if r[0] <= t <= r[1] else min(abs(r[0] - t), abs(r[1] - t)), default=None)
        if i0 > 0:
            r = near(w[i0][1])
            a = max(0, r[1] - .06) if r and min(abs(r[0] - w[i0][1]), abs(r[1] - w[i0][1])) < .7 else w[i0][1]
        if i1 < len(w) - 1:
            t = w[i1 + 1][1]
            r = near(t)
            e = r[0] + .13 if r and min(abs(r[0] - t), abs(r[1] - t)) < .7 else t
        y = x[int(a * SR):int(e * SR)].copy()
        n = int(.012 * SR)
        y[:n] *= np.linspace(0, 1, n)
        y[-4 * n:] *= np.linspace(1, 0, 4 * n)
        sf.write(S.out("audio", "seg", f"{i + 1}_0.wav"), y, SR)
        out.append((len(y) / SR, [(q[0], q[1] - a) for q in w[i0:i1 + 1]]))
    return out


def build(S):
    """Zeitplan: die Stimme fuehrt, Schnitte und Geraeusche sitzen auf Woertern."""
    V, M, t, pan, shots = cut_voice(S), scan(S), .12, [], []
    P = S.main
    for i, (b, (dur, words)) in enumerate(zip(S.spec["beats"], V)):
        v0 = t + b.get("gap", 0 if i == 0 else .22)
        v1 = v0 + dur

        def at(a):
            base, off = ANCH.match(a).groups()
            if base[0] == "@":
                k = find(words, base[1:])
                if k is None:
                    raise SystemExit(f"Short {S.spec['slug']}: Wort '{base[1:]}' kommt in Schritt {i + 1} nicht vor")
                v = v0 + max(0, words[k][1])
            else:
                v = v0 if base == "start" else v1
            return v + float(off or 0)
        for k, q in enumerate(b.get("shots", [])):
            u = 0. if i == 0 and k == 0 else at(q.get("at", "start-0.12"))
            shots.append(dict(q, t=round(u, 3), scene=q.get("scene", b["scene"])))
        fx = []
        for x in b.get("sfx", []):
            m = M[x["clip"]]
            a, z = x.get("cut") or (max(0, m["on"] - .35), m["end"] + .35)
            hit = min(max(x.get("hit", m["hit"]), a), z)
            fx.append((x["clip"], round(at(x["at"]) - hit + a, 3), a, z, x.get("gain", 0)))
        sc = P.by_id[b["scene"]]
        pan.append(dict(n=i + 1, t=t, end=v1, act=False, lines=[(f"{i + 1}_0", v0, v1)], sfx=fx, mute=[],
                        bed=b.get("bed", sc.get("bed"))))
        t = v1
    pan[-1]["end"] = T0 = T = round(t + S.spec.get("tail", .8), 2)
    tap = None
    if S.end:                                          # Schluss: Hinweis auf den ganzen Film
        ui_sounds(S)
        n, src = len(pan) + 1, P.path("audio", "seg", "end_0.wav")
        v0, lines, tap = T0 + .5, [], T0 + 2.4
        if os.path.exists(src):
            y, _ = sf.read(src, dtype="float32")
            sf.write(S.out("audio", "seg", f"{n}_0.wav"), y, SR)
            v1 = v0 + len(y) / SR - .1
            lines = [(f"{n}_0", v0, v1)]
            w = P.load("word_times.json").get("end_0", [])
            k = find(w, S.end["tap"])
            tap = v0 + w[k][1] + .3 if k is not None else v1 - .6
        else:
            print("Hinweis: Schlusssatz fehlt noch (items, dann fetch und cut), der Schluss bleibt stumm")
            lines = []
        T = round(max(tap + 1.7, lines[0][2] + .7 if lines else 0), 2)
        pan.append(dict(n=n, t=T0, end=T, act=False, mute=[], bed=pan[-1]["bed"], lines=lines or [],
                        sfx=[("_wischen", T0, 0, .42, -9), ("_tippen", tap, 0, .09, -2), ("_wischen", tap + .2, 0, .42, -9)]))
    S.save("schedule.json", dict(T=T, story=T0, tap=tap, pan=pan, shots=shots, intro=0, fade=[.03, .45]))
    act = S.spec.get("music")
    if not act:
        act = 1 + sum(bool(s.get("act")) for s in P.scenes[1:P.scenes.index(P.by_id[S.spec["beats"][0]["scene"]]) + 1])
    f = next((P.path("music", f"act{act}{e}") for e in (".mp3", ".wav") if os.path.exists(P.path("music", f"act{act}{e}"))), None)
    if f:
        x, a = decode(f, 2), int(S.spec.get("music_from", 20) * SR)
        sf.write(S.out("music", "act1.wav"), x[a:a + int((T + 4) * SR)], SR)
    return T


def wide(im):
    """Mittlerer 16:9-Ausschnitt fuer das Handy im Schluss."""
    h, w = im.shape[:2]
    nw, nh = min(w, h * 16 // 9), min(h, w * 9 // 16)
    return im[(h - nh) // 2:(h + nh) // 2, (w - nw) // 2:(w + nw) // 2]


class Frames:
    def __init__(self, S):
        self.S, P = S, S.main
        D = S.load("schedule.json")
        self.T, self.shots, self.pan, self.total, self.tap = D["story"], D["shots"], D["pan"], D["T"], D["tap"]
        self.card = None
        for i, s in enumerate(self.shots):
            y, h = PANELS[s.get("panel", "full")]
            z = s.get("zoom", [1., 1.12])
            f = s.get("from", [.5, .5])
            ends = [q["t"] for q in self.shots[i + 1:] if q.get("panel", "full") in ("full", s.get("panel", "full"))]
            s.update(y=y, h=h, z=z, a=f, b=s.get("to", f), end=(ends + [self.T])[0], im=None)
        self.src = Renderer.__new__(Renderer)          # nur Bildquelle und Blasen, keine Comicwand
        self.src.P = P
        self.balloons = []
        for i, b in enumerate(S.spec["beats"]):
            q = b.get("balloon")
            if not q:
                continue
            line = P.by_id[b["scene"]]["lines"][b.get("line", 0)]
            q = {**{k: v for k, v in (line.get("balloon") or {}).items() if k in ("text", "style")}, **q}
            v0, v1 = self.pan[i]["lines"][0][1:]
            tip = q.pop("tail", None)
            if tip:                                    # Mund im Bild -> Punkt auf dem Bildschirm
                m = v0 + .6
                s = next(x for x in reversed(self.shots) if x["t"] <= m and x["scene"] == b["scene"])
                A = self.affine(s, m)
                sw, sh = self.src.size(s["scene"])
                X = A @ np.array([tip[0] * sw, tip[1] * sh, 1.])
                q["tail"] = [X[0] / W, (X[1] + s["y"]) / H]
            # mit Pfeil gehoert die Blase zu diesem Bild und verschwindet beim Schnitt, sonst steht sie bis zum Satzende
            nxt = [x["t"] for x in self.shots if x["t"] > (v0 if tip else v1 - .3)]
            c, a, ax, ay, tp = self.src.balloon(0, q, (0, 0, W, H), .056 if q.get("style") != "shout" else .085)
            p = cv2.merge([c, a]).astype(np.float32)
            p[..., :3] *= p[..., 3:] / 255
            self.balloons.append((v0 - .06, (nxt + [self.T])[0], p.clip(0, 255).astype(np.uint8), ax, ay, tp))

    def affine(self, s, t):
        """Quellbild -> Ausschnitt. Zoom 1 fuellt das Hochformat gerade aus."""
        sw, sh = self.src.size(s["scene"])
        u = clamp((t - s["t"]) / max(.1, s["end"] - s["t"]), 0, 1)
        e = u * .55 + smooth(u) * .45
        k = max(W / sw, s["h"] / sh) * (s["z"][0] + (s["z"][1] - s["z"][0]) * e)
        hw, hh = W / 2 / k, s["h"] / 2 / k
        x = clamp((s["a"][0] + (s["b"][0] - s["a"][0]) * e) * sw, hw, sw - hw)
        y = clamp((s["a"][1] + (s["b"][1] - s["a"][1]) * e) * sh, hh, sh - hh)
        q = s.get("shake")
        if q is not None and 0 <= t - s["t"] - q < .7:
            d = t - s["t"] - q
            x += 26 * np.exp(-6 * d) * np.sin(71 * d)
            y += 20 * np.exp(-6 * d) * np.sin(57 * d + 1)
        return np.array([[k, 0, W / 2 - x * k], [0, k, s["h"] / 2 - y * k]])

    def panel(self, s, t):
        if s["im"] is None:                            # einmal in Endgroesse skalieren und schaerfen
            for o in self.shots:
                if o["end"] < t - 1:
                    o["im"] = None
            sc = self.S.main.by_id[s["scene"]]
            im = self.src.source(s["scene"])
            l, tp, r, b = sc.get("trim", [0, 0, 0, 0])
            if any((l, tp, r, b)):                     # Papierrand weg, dann wieder auf volle Groesse
                h, w = im.shape[:2]
                im = im[int(tp * h):int((1 - b) * h), int(l * w):int((1 - r) * w)]
            sw, sh = self.src.size(s["scene"])
            k = max(W / sw, s["h"] / sh) * max(s["z"])
            im = cv2.resize(im, (int(sw * k), int(sh * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4)
            s["im"], s["k"] = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0), k
        A = self.affine(s, t)
        A[:, :2] /= s["k"]
        return cv2.warpAffine(s["im"], A, (W, s["h"]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def frame(self, n):
        t = n / FPS
        if self.S.end and t >= self.T:
            if self.card is None:
                sid = self.S.end.get("scene", self.S.main.scenes[0]["id"])
                c = cover.spec(self.S.main)             # Startbild zeigen, wenn es eins gibt, sonst eine Szene
                film = cv2.imread(c["path"]) if c and "scene" not in self.S.end else wide(self.src.source(sid))
                self.card = endcard.Card(self.story(self.T - 1 / FPS), film, dict(self.S.end, plain=bool(c)), self.T, self.tap)
            return self.card.frame(t)
        return self.story(t)

    def story(self, t):
        f = np.zeros((H, W, 3), np.uint8)
        for i, s in enumerate(self.shots):
            if s["t"] > t or t >= s["end"] + .3:
                continue
            p, d = self.panel(s, t), t - s["t"]
            off = 0
            if i and s.get("cut", "slide") == "slide" and d < .27:      # Panel schiebt sich herein
                off = int(W * (1 - smooth(d / .27)) * (1 if i % 2 else -1))
            y, h = s["y"], s["h"]
            if off > 0:
                f[y:y + h, off:] = p[:, :W - off]
                f[y:y + h, max(0, off - GUT):off] = 0
            elif off < 0:
                f[y:y + h, :W + off] = p[:, -off:]
                f[y:y + h, W + off:W + off + GUT] = 0
            else:
                f[y:y + h] = p
        if any(s.get("panel", "full") != "full" and s["t"] + .2 <= t < s["end"] for s in self.shots):
            f[HALF:HALF + GUT] = 0
        for a, b, p, ax, ay, tip in self.balloons:
            d = t - a
            if d < 0 or t >= b:
                continue
            s = .80 + .20 * (1 - (1 - min(1, d / .22)) ** 3)
            M = np.array([[s, 0, tip[0] * (1 - s) + s * ax], [0, s, tip[1] * (1 - s) + s * ay]])
            g = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_LINEAR)
            if d < .12:
                g = cv2.convertScaleAbs(g, alpha=d / .12)
            al = 255 - g[..., 3]
            f = cv2.add(cv2.multiply(f, cv2.merge([al] * 3), scale=1 / 255), g[..., :3])
        return f


def sheet(S, R):
    """Kontrollbogen: jede Einstellung am Anfang und am Ende, Blasen nach dem Aufklappen."""
    T = sorted({round(x, 2) for s in R.shots for x in (s["t"] + .35, s["end"] - .12)} | {round(b[0] + .5, 2) for b in R.balloons}
               | ({round(R.T + x, 2) for x in (.2, 1.2)} | {round(R.tap + x, 2) for x in (.02, 1.3)} if S.end else set()))
    q = []
    for t in T:
        f = R.frame(int(t * FPS))
        cv2.putText(f, f"{t:.1f}s", (30, H - 40), 0, 2.2, (0, 0, 0), 14)
        cv2.putText(f, f"{t:.1f}s", (30, H - 40), 0, 2.2, (255, 255, 255), 5)
        q.append(cv2.resize(f, (432, 768), interpolation=cv2.INTER_AREA))
    c = 5
    while len(q) % c:
        q.append(np.zeros_like(q[0]))
    p = S.main.out("work", "sheets", f"short_{S.spec['slug']}.jpg")
    cv2.imwrite(p, np.vstack([np.hstack(q[i:i + c]) for i in range(0, len(q), c)]), [1, 90])
    print("ansehen:", p)


def qa(path, T, story):
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                                   capture_output=True, text=True, check=True).stdout)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    I, pk = mixer.measure(path)
    tests = {"1080x1920, 30 Bilder/s": (v["width"], v["height"], v["r_frame_rate"]) == (W, H, "30/1"),
             "genau Bild und Ton, keine Untertitel": sorted(s["codec_type"] for s in pr["streams"]) == ["audio", "video"],
             f"Geschichte {story:.1f} s (12 bis 18), mit Schluss {T:.1f} s": 12 <= story <= 18 and abs(float(pr["format"]["duration"]) - T) < .2,
             f"Ton {I:.1f} LUFS, Spitze {pk:.1f}": abs(I + 14) <= 1 and pk <= -1}
    for k, ok in tests.items():
        print("ok    " if ok else "FEHLER", k)
    return all(tests.values())


def run(P, args):
    E, warn = check(P)
    for x in warn:
        print("Hinweis:", x)
    if E:
        raise SystemExit("\n".join(E))
    only, good = [a for a in args if not a.startswith("--")], True
    for i, spec in enumerate(P.d.get("shorts", [])):
        if only and spec["slug"] not in only:
            continue
        S = Short(P, spec)
        T = build(S)
        print(f"--- Short {i + 1} '{spec['slug']}': {T:.1f} s")
        R = Frames(S)
        sheet(S, R)
        if "--bogen" in args:
            continue
        mixer.mix(S)
        out = P.out("out", "shorts", f"{i + 1}_{spec['slug']}.mp4")
        e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-i", S.path("work", "master.m4a"), "-map", "0:v", "-map", "1:a",
                              "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                              "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                              "-c:a", "copy", "-sn", "-t", str(T), "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for n in range(int(T * FPS)):
            e.stdin.write(cv2.cvtColor(R.frame(n), cv2.COLOR_BGR2RGB).tobytes())
        e.stdin.close()
        if e.wait():
            raise SystemExit("ffmpeg ist fehlgeschlagen")
        good &= qa(out, T, R.T)
        print(out)
    if not good:
        raise SystemExit(1)
