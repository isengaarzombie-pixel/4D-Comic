"""Testprojekt mit gezeichneten Platzhaltern und kuenstlicher Stimme: prueft die ganze Kette ohne KI-Dienste."""
import json, os
import cv2, numpy as np, soundfile as sf
from .core import SR, Project, strip_tags

TXT = ["Dies ist die erste Szene. Sie zeigt nur eine Flaeche und einen Mond. Mehr braucht der Test nicht.",
       "Hier beginnt die zweite Szene, und die Kamera gleitet ruhig zum naechsten Bild.",
       "Die dritte Szene steht daneben. Niemand hat es eilig, denn die Stimme gibt das Tempo vor.",
       "In der vierten Szene knallt eine Tuer, genau auf dem richtigen Wort.",
       "Die fuenfte Szene schliesst die Seite ab und fuehrt in den zweiten Akt.",
       "Zum Schluss sehen wir die ganze Wand. Damit endet der Test."]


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


def make(root):
    os.makedirs(os.path.join(root, "images"), exist_ok=True)
    sc = []
    for i, tx in enumerate(TXT):
        s = dict(id=i + 1, prompt="demo", bed="wind", lines=[dict(who="N", text=tx)], sfx=[], tail=.4,
                 camera={"from": [.5, .5], "to": [.62, .42], "zoom": [1, 1.25]})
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
             music=[{"prompt": "a"}, {"prompt": "b"}], scenes=sc, shorts=[
                 dict(slug=f"demo_{k}", music_from=2, tail=k * 1.3, beats=[
                     dict(scene=a, shots=[{"from": [.4, .5], "to": [.6, .4]}]),
                     dict(scene=b, shots=[dict(panel="top"), {"panel": "bottom", "from": [.7, .5], "at": "start+0.6"},
                                          dict(at="end-1.2", cut="hard", shake=0, zoom=[1, 1.3])],
                          sfx=[dict(clip="hit", at="end-1.2")])]) for k, a, b in ((1, 1, 2), (2, 3, 4), (3, 5, 6))])
    with open(os.path.join(root, "project.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    P, words = Project(root), {}
    for i in range(6):
        g = np.linspace(0, 1, 1530)[:, None, None]
        c0, c1 = np.random.RandomState(i).randint(20, 110, 3), np.random.RandomState(i + 50).randint(70, 210, 3)
        im = np.broadcast_to(c0 * (1 - g) + c1 * g, (1530, 2720, 3)).astype(np.uint8).copy()
        cv2.circle(im, (1500 + 90 * i, 500), 220, (215, 235, 245), -1, cv2.LINE_AA)
        cv2.fillPoly(im, [np.array([[0, 1530], [700, 900], [1200, 1200], [1900, 800], [2720, 1300], [2720, 1530]])], (25, 20, 22), cv2.LINE_AA)
        cv2.imwrite(P.out("images", f"{i + 1:02d}.jpg"), im)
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
