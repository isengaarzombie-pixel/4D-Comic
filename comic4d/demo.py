"""Testprojekt mit gezeichneten Platzhaltern und kuenstlicher Stimme: prueft die ganze Kette ohne KI-Dienste."""
import json, os
import cv2, numpy as np, soundfile as sf
from . import layout, panels, prompts
from .core import SR, Project, strip_tags

TXT = ["Dies ist die erste Szene. Sie zeigt nur eine Flaeche und einen Mond. Mehr braucht der Test nicht.",
       "Hier beginnt die zweite Szene, und die Kamera gleitet ruhig zum naechsten Bild.",
       "Die dritte Szene steht daneben. Niemand hat es eilig, denn die Stimme gibt das Tempo vor.",
       "In der vierten Szene knallt eine Tuer, genau auf dem richtigen Wort.",
       "Die fuenfte Szene schliesst die Seite ab und fuehrt in den zweiten Akt.",
       "Zum Schluss sehen wir die ganze Wand. Damit endet der Test."]


CAM = ["wide shot, high angle, a moon", "close-up, low angle, a moon", "medium shot, eye level, a moon",
       "extreme close-up, from behind, a moon", "wide shot, low angle, a moon", "wide shot, bird's-eye view, a moon"]


def babble(n, seed):
    """Sprachaehnliches Geraeusch: ein Silbenstoss je Wort. Liefert Ton und Wortlaenge."""
    r = np.random.RandomState(seed)
    L = int(SR * (.12 + .035 * n))
    t = np.arange(L) / SR
    f = r.uniform(105, 150)
    x = sum(np.sin(2 * np.pi * f * k * t + r.rand() * 6) / k for k in range(1, 14))
    return (x * np.hanning(L) * .12).astype(np.float32)


def speak(text, seed):
    out, words, t = [np.zeros(int(.1 * SR), np.float32)], [], .1
    for p in strip_tags(text).split("\n\n"):
        for w in p.split():
            x = babble(len(w), seed)
            words.append(dict(text=w, start=t, end=t + len(x) / SR, type="word"))
            gap = .5 if w[-1] in ".!?" else .22 if w[-1] == "," else .03
            out += [x, np.zeros(int(gap * SR), np.float32)]
            t += len(x) / SR + int(gap * SR) / SR
        out.append(np.zeros(int(.7 * SR), np.float32))
        t += int(.7 * SR) / SR
    return np.concatenate(out), words


def drawing(i, w, h):
    g = np.linspace(0, 1, h)[:, None, None]
    c0, c1 = np.random.RandomState(i).randint(20, 110, 3), np.random.RandomState(i + 50).randint(70, 210, 3)
    im = np.broadcast_to(c0 * (1 - g) + c1 * g, (h, w, 3)).astype(np.uint8).copy()
    cv2.circle(im, (int(w * .6), int(h * .33)), min(w, h) // 7, (215, 235, 245), -1, cv2.LINE_AA)
    q = np.array([[0, 1], [.26, .59], [.44, .78], [.7, .52], [1, .85], [1, 1]]) * (w, h)
    cv2.fillPoly(im, [q.astype(np.int32)], (25, 20, 22), cv2.LINE_AA)
    return im


def make(root):
    os.makedirs(os.path.join(root, "images"), exist_ok=True)
    sc = []
    for i, tx in enumerate(TXT):
        s = dict(id=i + 1, prompt=CAM[i], bed="wind", lines=[dict(who="N", text=tx)], sfx=[], tail=.4,
                 camera={"from": [.5, .5], "to": [.62, .42], "zoom": [1, 1.25]})
        if i == 3:
            s.update(cut=True)
        if i in (1, 4):
            del s["camera"]
        if i in (0, 5):
            s["splash"] = True
        sc.append(s)
    sc[1]["lines"].append(dict(who="A", text="[softly] Ist da jemand?", gap=.6, effect="phone", balloon=dict(
        text="Ist da jemand?", x=.2, y=.2, w=.24, tail=[.45, .5], style="phone")))
    sc[2]["lines"].append(dict(who="A", text="[whispers] Nicht umdrehen.", effect="creature", balloon=dict(
        text="Nicht umdrehen.", x=.8, y=.2, w=.24, tail=[.55, .5], style="creature")))
    sc[3].update(sfx=[dict(clip="hit", at="L0@knallt", gain=0)], shake={"at": "L0@knallt"})
    sc[5].update(act=True, music_mute=[{"from": "L0.end", "to": "end"}], tail=2.)
    d = dict(title="DEMO", slug="demo", end_text="ENDE", style="", voices={"N": {"voice_id": "x"}, "A": {"voice_id": "x"}},
             beds={"wind": {"prompt": "wind"}}, sfx={"hit": {"prompt": "hit", "deep": True}},
             cover=dict(corners=[[.34, .08], [.66, .08], [.67, .93], [.34, .93]], sfx="hit"),
             music=[{"prompt": "a"}, {"prompt": "b"}], scenes=sc,
             pages=[[1], {"scenes": [2, 3, 4, 5], "layout": "saeule4"}, [6]], shorts=[
                 dict(slug=f"demo_{k}", music_from=2, tail=k * 1.3, beats=[
                     dict(scene=a, shots=[{"from": [.4, .5], "to": [.6, .4]}]),
                     dict(scene=b, shots=[dict(panel="top"), {"panel": "bottom", "from": [.7, .5], "at": "start+0.6"},
                                          dict(at="end-1.2", cut="hard", shake=0, zoom=[1, 1.3])],
                          sfx=[dict(clip="hit", at="end-1.2")])]) for k, a, b in ((1, 1, 2), (2, 3, 4), (3, 5, 6))])
    with open(os.path.join(root, "project.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    P, words = Project(root), {}
    for nr, (ids, lay) in enumerate(zip(layout.pages(P), layout.page_layouts(P)), 1):    # ganze Seiten mit wackeligen Rahmen
        page = np.full((1530, 2720, 3), (205, 228, 238), np.uint8)
        for i, (x, y, w, h) in zip(ids, layout.rects(lay, .02, .036, .96, .928, .014, .025) if lay else [(0, 0, 1, 1)]):
            x, y, w, h = int(x * 2720), int(y * 1530), int(w * 2720), int(h * 1530)
            page[y:y + h, x:x + w] = drawing(i, w, h)
            if lay:
                r = np.random.RandomState(i)
                q = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
                for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
                    u = np.linspace(0, 1, 9)[:, None]
                    L = np.array([x0, y0]) * (1 - u) + np.array([x1, y1]) * u + r.randint(-4, 5, (9, 2))
                    cv2.polylines(page, [L.astype(np.int32)], False, (12, 12, 14), 14, cv2.LINE_AA)
        cv2.imwrite(P.out("pages", f"SEITE {nr:02d}.jpg"), page)
    prompts.run(P)
    panels.run(P)
    im = np.full((1530, 2720, 3), (38, 62, 96), np.uint8)                       # Tisch mit Heft
    cv2.fillPoly(im, [np.array([[925, 122], [1795, 122], [1822, 1423], [925, 1423]])], (70, 190, 225), cv2.LINE_AA)
    cv2.putText(im, "4D COMIC", (985, 360), 0, 4.6, (40, 40, 190), 22, cv2.LINE_AA)
    cv2.putText(im, "DEMO", (1120, 800), 0, 6, (20, 20, 24), 26, cv2.LINE_AA)
    cv2.imwrite(P.out("images", "cover.jpg"), im)
    for k, it in enumerate(P.voice_items()):
        x, words[it["file"]] = speak(it["text"], k)
        sf.write(P.out("audio", "raw", it["file"] + ".wav"), x, SR)
    P.save("words.json", words)
    r, t = np.random.RandomState(0), np.arange(3 * SR) / SR
    sf.write(P.out("sfx", "hit.wav"), r.randn(len(t)) * np.exp(-t * 7) * .5 + np.sin(2 * np.pi * 55 * t) * np.exp(-t * 4) * .6, SR)
    sf.write(P.out("beds", "wind.wav"), np.convolve(r.randn(12 * SR), np.ones(60) / 60, "same") * .3, SR)
    for m, f0 in ((1, 110), (2, 82)):
        t = np.arange(25 * SR) / SR
        sf.write(P.out("music", f"act{m}.wav"), sum(np.sin(2 * np.pi * f0 * k * t) for k in (1, 1.5, 2)) * .1 * (1 + .3 * np.sin(t)), SR)
    print("Testprojekt angelegt:", root)
