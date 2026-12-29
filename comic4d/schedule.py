"""Zeitplan: die Stimme fuehrt, Bild und Geraeusche folgen."""
import glob, os, re
import numpy as np
from . import cover
from .core import ANCHOR, SR, decode

INTRO = 5.6      # Sekunden Titelflug ueber die Comicwand
OUTRO = 8.5


def scan(P):
    """Einsatz, Treffer und Ende jedes Geraeuschs messen."""
    M = {}
    for f in sorted(glob.glob(P.path("sfx", "*"))):
        x = decode(f)
        h = SR // 100
        e = np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, max(1, len(x) - h), h)])
        pk = e.max() + 1e-9
        on = int(np.argmax(e > pk * .06))
        M[os.path.splitext(os.path.basename(f))[0]] = dict(
            on=on / 100, hit=int(np.argmax(e > pk * .5)) / 100,
            end=(len(e) - int(np.argmax(e[::-1] > pk * .05))) / 100)
    return M


def build(P):
    seg, words = P.load("seg.json"), P.load("word_times.json")
    M, warn = scan(P), []
    t, pan = INTRO, []
    for i, s in enumerate(P.scenes):
        act = bool(s.get("act")) and i > 0
        glide = 0 if i == 0 else s.get("glide", 0 if s.get("cut") else 3.3 if act else 2.1)
        q = t + (.5 if i == 0 else (1.2 if act else 0) + s.get("voice_delay", .45 if s.get("cut") else 1.05))
        lines = []
        for j, l in enumerate(s["lines"]):
            if j:
                q = lines[-1][2] + l.get("gap", .55)
            lines.append((f"{s['id']}_{j}", q, q + seg[f"{s['id']}_{j}"] - .14))
        end = lines[-1][2] + s.get("tail", .3)

        def at(a):
            base, off = ANCHOR.match(a).groups()
            off = float(off or 0)
            if base == "arrive":
                v = t + glide * .72
            elif base == "start":
                v = t
            elif base == "end":
                v = end
            elif "@" in base:
                j, w = base[1:].split("@")
                key = f"{s['id']}_{j}"
                c = lambda z: re.sub(r"[^\w]", "", z).lower()
                hit = [x for x in words.get(key, []) if c(x[0]) == c(w)]
                if not hit:
                    warn.append(f"Szene {s['id']}: Wort '{w}' nicht in den Zeitmarken, nehme die Zeilenmitte")
                v = lines[int(j)][1] + (hit[0][1] if hit else (lines[int(j)][2] - lines[int(j)][1]) / 2)
            else:
                j, side = base[1:].split(".")
                v = lines[int(j)][1 if side == "start" else 2]
            return v + off
        fx = []
        for x in s.get("sfx", []):
            if x["clip"] not in M:
                warn.append(f"Szene {s['id']}: sfx/{x['clip']} fehlt")
                continue
            m = M[x["clip"]]
            a, b = x.get("cut") or (max(0, m["on"] - .35), m["end"] + .35)
            hit = x.get("hit", m["hit"])
            hit = min(max(hit, a), b)
            fx.append((x["clip"], round(at(x["at"]) - hit + a, 3), a, b, x.get("gain", 0)))
        sh = s.get("shake")
        pan.append(dict(n=s["id"], t=round(t, 3), tr=glide, end=round(end, 3), act=act, lines=lines, sfx=fx,
                        bed=s.get("bed"), shake=[(round(at(sh["at"]), 3), sh.get("amount", 1.))] if sh else [],
                        mute=[(round(at(m["from"]), 3), round(at(m["to"]), 3)) for m in s.get("music_mute", [])]))
        t = end
    c = P.d.get("cover") or {}
    if c.get("sfx") in M:                                # Umschlag klappt auf
        m = M[c["sfx"]]
        pan[0]["sfx"].append((c["sfx"], round(cover.OPEN + .1 - m["on"], 3), 0, m["end"] + .3, c.get("gain", 0)))
    S = dict(T=round(t + OUTRO, 2), pan=pan)
    P.save("schedule.json", S)
    L = [l for p in pan for l in p["lines"]]
    dur = [p["end"] - p["t"] for p in pan]
    talk = sum(l[2] - l[1] for l in L) / S["T"]
    acts = [0] + [p["t"] for p in pan if p["act"]] + [S["T"]]
    print(f"Laenge {S['T'] / 60:.1f} min, {np.mean(dur):.1f} s je Bild (kuerzestes {min(dur):.1f} s), Sprachanteil {talk:.0%}")
    print("Akte (s):", [round(b - a) for a, b in zip(acts, acts[1:])])
    if np.mean(dur) < 8:
        warn.append("Bilder stehen im Schnitt unter 8 s: wirkt schnell hektisch, Szenen zusammenlegen")
    if talk < .6:
        warn.append("Sprachanteil unter 60 %: die Geschichte wirkt leicht abgehackt")
    for w in warn:
        print("Hinweis:", w)
