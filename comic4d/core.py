"""Projektdatei laden, pruefen und gemeinsame Helfer."""
import json, os, re, subprocess
import numpy as np

SR = 48000
AR = 9 / 16                 # Seiten- und Videoformat 16:9
SRC_W, SRC_H = 2720, 1530   # interne Arbeitsgroesse jedes Szenenbilds
STYLES = {"normal", "phone", "whisper", "creature", "shout"}
EFFECTS = {None, "phone", "creature", "wall", "room", "scream"}
ANCHOR = re.compile(r"^(arrive|start|end|L\d+\.(?:start|end)|L\d+@[^\s+-]+)([+-]\d+(?:\.\d+)?)?$")


def strip_tags(s):
    return re.sub(r"\[.*?\]\s*", "", s).strip()


def norm(s):
    return " ".join((s or "").split())


class Project:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        with open(self.path("project.json"), encoding="utf-8") as f:
            self.d = json.load(f)
        self.scenes = self.d["scenes"]
        self.by_id = {s["id"]: s for s in self.scenes}
        self.narrator = self.d.get("narrator", "N")

    def path(self, *p):
        return os.path.join(self.root, *p)

    def out(self, *p):
        q = self.path(*p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        return q

    def load(self, name):
        with open(self.path("work", name), encoding="utf-8") as f:
            return json.load(f)

    def save(self, name, obj):
        with open(self.out("work", name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    def image(self, sid):
        for e in ("jpg", "jpeg", "png", "webp"):
            for n in (f"{sid:02d}", str(sid)):
                p = self.path("images", f"{n}.{e}")
                if os.path.exists(p):
                    return p
        return None

    # ---------------------------------------------------------- Sprechtexte
    def voice_items(self):
        """Erzaehler: lange Takes ueber mehrere Szenen. Dialog: ein Take je Zeile.

        Ein neuer Erzaehler-Take beginnt bei einer Szene mit "tone" oder wenn
        der laufende Take zu lang wuerde.
        """
        limit = self.d.get("pace", {}).get("take_chars", 850)
        takes, cur = [], None
        for s in self.scenes:
            idx = [j for j, l in enumerate(s["lines"]) if l["who"] == self.narrator]
            if not idx:
                continue
            txt = [strip_tags(s["lines"][j]["text"]) for j in idx]
            if cur is None or s.get("tone") or cur["n"] + sum(map(len, txt)) > limit:
                cur = dict(tone=s.get("tone") or (cur["tone"] if cur else "[calm]"), parts=[], keys=[], n=0)
                takes.append(cur)
            cur["parts"] += txt
            cur["keys"] += [f"{s['id']}_{j}" for j in idx]
            cur["n"] += sum(map(len, txt))
        items = [dict(file=f"take_{i + 1:02d}", who=self.narrator, keys=t["keys"],
                      text=t["tone"] + " " + "\n\n".join(t["parts"])) for i, t in enumerate(takes)]
        for s in self.scenes:
            for j, l in enumerate(s["lines"]):
                if l["who"] != self.narrator:
                    items.append(dict(file=f"line_{s['id']}_{j}", who=l["who"], keys=[f"{s['id']}_{j}"], text=l["text"]))
        from .endcard import config
        if self.d.get("shorts") and config(self):          # ein Satz fuer den Schluss aller Shorts
            items.append(dict(file="short_end", who=self.narrator, keys=["end_0"], text=config(self)["text"]))
        return items

    # ---------------------------------------------------------- Pruefung
    def check(self, need_images=False):
        E, W = [], []
        ids = [s["id"] for s in self.scenes]
        if len(set(ids)) != len(ids):
            E.append("Szenen-ids sind nicht eindeutig")
        V, B, X = self.d.get("voices", {}), self.d.get("beds", {}), self.d.get("sfx", {})
        for s in self.scenes:
            n = f"Szene {s['id']}"
            if not s.get("lines"):
                E.append(f"{n}: keine Sprechzeile")
                continue
            if s.get("bed") and s["bed"] not in B:
                E.append(f"{n}: Atmo '{s['bed']}' fehlt unter beds")
            anchors = [(x["at"], x.get("clip")) for x in s.get("sfx", [])]
            if s.get("shake"):
                anchors.append((s["shake"]["at"], None))
            for m in s.get("music_mute", []):
                anchors += [(m["from"], None), (m["to"], None)]
            for a, clip in anchors:
                if clip and clip not in X:
                    E.append(f"{n}: Geraeusch '{clip}' fehlt unter sfx")
                if not ANCHOR.match(a):
                    E.append(f"{n}: Anker '{a}' ist ungueltig")
                m = re.match(r"L(\d+)", a)
                if m and int(m[1]) >= len(s["lines"]):
                    E.append(f"{n}: Anker '{a}' zeigt auf eine Zeile, die es nicht gibt")
            for j, l in enumerate(s["lines"]):
                if l["who"] not in V:
                    E.append(f"{n}: Stimme '{l['who']}' fehlt unter voices")
                if l.get("effect") not in EFFECTS:
                    E.append(f"{n}: unbekannter effect '{l['effect']}'")
                b = l.get("balloon")
                if b and b.get("style", "normal") not in STYLES:
                    E.append(f"{n}: unbekannter Blasenstil '{b['style']}'")
                if l["who"] != self.narrator and not b:
                    W.append(f"{n}: Dialogzeile {j} hat keine Sprechblase")
                if l["who"] == self.narrator and re.search(r"\d", strip_tags(l["text"])):
                    W.append(f"{n}: Ziffern im Sprechtext, besser ausschreiben")
            words = sum(len(strip_tags(l["text"]).split()) for l in s["lines"])
            if words > 60:
                W.append(f"{n}: {words} Woerter, das Bild steht dann ueber 20 Sekunden")
            if need_images and not self.image(s["id"]):
                E.append(f"{n}: Bild fehlt in images/")
        from .layout import pages
        solo = [p[0] for p in pages(self) if len(p) == 1 and not self.by_id[p[0]].get("splash")]
        if solo:
            W.append(f"Szene {', '.join(map(str, solo))} steht allein auf einer Seite und kostet ein ganzes Bild: "
                     "Szenenzahl anpassen, damit Seiten mit 4 oder 5 Panels aufgehen")
        c = self.d.get("cover")
        if c:
            if c.get("sfx") and c["sfx"] not in X:
                E.append(f"cover: Geraeusch '{c['sfx']}' fehlt unter sfx")
            if need_images:
                if not os.path.exists(self.path(c.get("image", "images/cover.jpg"))):
                    E.append("cover: Startbild fehlt")
                if len(c.get("corners") or []) != 4:
                    E.append("cover: corners fehlen (vier Ecken des obersten Hefts, links oben im Uhrzeigersinn, Anteile 0 bis 1)")
        else:
            W.append("Kein Startbild (cover) angegeben, der Film beginnt mit dem Titelflug")
        for k, v in V.items():
            if not v.get("voice_id"):
                W.append(f"Stimme {k}: voice_id fehlt noch")
        if self.scenes and self.scenes[0].get("act"):
            W.append("Die erste Szene braucht kein act, der erste Akt beginnt dort automatisch")
        return E, W


# -------------------------------------------------------------- Audiohelfer
def decode(path, ch=1):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.float32).copy()
    return x if ch == 1 else x.reshape(-1, ch)


def silences(x, floor=30, min_len=.16):
    """Sprechpausen finden. Liefert [(von, bis)], Sprachbeginn, Sprachende in Sekunden."""
    h = SR // 100
    e = np.array([np.sqrt((x[i:i + h] ** 2).mean() + 1e-12) for i in range(0, len(x) - h, h)])
    db = np.convolve(20 * np.log10(e), np.ones(5) / 5, "same")
    q = db < np.percentile(db, 95) - floor
    R, i = [], 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]:
                j += 1
            if j - i >= min_len * 100:
                R.append((i / 100, j / 100))
            i = j
        else:
            i += 1
    act = np.where(~q)[0]
    return R, act[0] / 100, act[-1] / 100 + .01
