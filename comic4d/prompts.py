"""Bildprompts aus Stil, Figuren und Szenen zusammensetzen: ein Prompt je Comicseite, nie einer je Panel."""
import glob, os, re
from . import cover
from .core import AR
from .layout import page_layouts, pages, rects, split

PAGE = ("Draw one complete comic book page, landscape 16:9, with exactly {} separate rectangular panels of clearly DIFFERENT "
        "sizes and shapes. {} {} Every panel has a black hand-inked frame, all panels are separated by "
        "straight, even, empty cream-coloured gutters, with an equal cream margin around the page. Nothing overlaps a frame, no "
        "figure or object reaches out of its panel, no merged panels, no extra panels, no insets. Every panel is its own complete "
        "picture of a different moment, with the important things away from the panel edges. Cinematic storytelling like cuts in a "
        "film: every panel has a clearly different camera distance and camera angle, follow the camera given in each panel exactly. ")
SINGLE = "One single full-bleed comic illustration, landscape 16:9, no panel borders. "
CLEAN = "No text, no lettering, no speech balloons, no caption boxes, no panel numbers. "
REF = "Use the reference sheet only for the look and relative size of the characters, never copy its layout or labels. "
ONLY = "Every panel shows only the characters named in its own description. The same character looks identical in all panels. "

ORDER = """Du erzeugst ganze Comicseiten für einen Comicfilm. Halte dich genau an diese Regeln:

1. Bildmodell Nano Banana 3, Querformat 16:9, Auflösung 2K, genau ein Bild pro Eintrag.
2. Jede SEITE ist EIN Bild: eine fertige Comicseite mit mehreren, unterschiedlich großen Panels. Mach daraus kein gleichmäßiges Raster und zerlege eine Seite niemals in einzelne Bilder pro Panel.
3. Übernimm den Prompt eines Eintrags vollständig und Wort für Wort auf Englisch, bis zum Ende des letzten PANEL, in einem einzigen Auftrag.
4. Benenne das fertige Bild genau wie den Eintrag, zum Beispiel SEITE 01.
5. Hänge das Besetzungsblatt nur an, wenn es in der Zeile "Referenz" steht.
6. Keine Varianten und keine Wiederholungen ohne Rückfrage. Frage nur einmal am Anfang nach der Freigabe.
7. Wenn eine Seite scheitert oder das Limit erreicht ist, hör auf und nenne die Namen, die fehlen.
"""


def cast_prompt(P):
    C = P.d.get("cast", [])
    L = " ".join(f"{i + 1}) {c['name'].upper()}: {c['look']}" for i, c in enumerate(C))
    return (f"Character cast sheet, landscape 16:9, clean plain paper background, {len(C)} characters side by side, "
            f"full body, standing on the same ground line, strictly true to scale to each other, plus one large head portrait "
            f"above each of them. {P.d['style']} A small hand-lettered name below each figure. {L}")


def scene_text(P, s):
    t = s["prompt"].strip()
    for c in P.d.get("cast", []):
        if c.get("keep") and c["name"].upper() in s["prompt"] and not s.get("no_keep"):
            t += " " + c["keep"].strip()
    return t


def describe(node):
    """Schnittbaum in Worten: Reihen und Spalten mit Anteilen und Panelnummern."""
    n = 0

    def go(k, name):
        nonlocal n
        d, W, K = split(k)
        rows, parts, later = d == "rows", [], []
        for i, (p, c) in enumerate(zip(W, K)):
            size = f"{p:.0%} of the {'height' if rows else 'width'}"
            word = ("row" if rows else "column") + f" {i + 1}"
            if c:
                sub = f"{word} of {name}" if name != "the page" else word
                a = n + 1
                txt = go(c, sub)
                parts.append(f"{word} ({size}) holds panels {a} to {n}")
                later.append(txt)
            else:
                n += 1
                parts.append(f"{word} ({size}) is panel {n} alone")
        order = "stacked rows from top to bottom" if rows else "columns side by side from left to right"
        t = f"{name[0].upper() + name[1:]} is divided into {len(W)} {order}: " + ", ".join(parts) + "."
        return " ".join([t] + later)
    return go(node, "the page")


def extremes(lay):
    a = [q[2] * q[3] for q in rects(lay)]
    return f"Panel {a.index(max(a)) + 1} is clearly the largest, panel {a.index(min(a)) + 1} clearly the smallest."


def shape(q):
    x, y, w, h = q
    hor = "full width" if w > .95 else "left" if x < .02 else "right" if x + w > .98 else "centre"
    ver = "full height" if h > .95 else "top" if y < .02 else "bottom" if y + h > .98 else "middle"
    r = w / h / AR
    form = ("tall narrow upright panel" if r < .85 else "almost square panel" if r < 1.25 else
            "landscape panel" if r < 2.4 else "very wide panoramic panel")
    return f"{ver}, {hor}, {form}, {w:.0%} of the page width, {h:.0%} of the page height"


SIZES = [("extreme close-up", "extreme close"), ("close-up", "close-up|close up|closeup|insert shot"),
         ("medium", "medium"), ("wide", "wide|establishing|panorama|long shot|full shot")]
ANGLES = [("low", "low[- ]angle|worm'?s[- ]eye|from below"), ("high", "high[- ]angle|bird'?s[- ]eye|from above|overhead|top[- ]down"),
          ("shoulder", "over[- ](?:the|his|her)[- ]shoulder|over .{1,20} shoulder"), ("pov", r"\bpov\b|point of view|through the eyes"),
          ("behind", "from behind|silhouette"), ("dutch", "dutch|tilted camera"), ("side", "side view|profile|split-level|cutaway"),
          ("eye", "eye[- ]level|frontal|straight on")]


def shot(text):
    """Einstellung und Kamerawinkel aus dem Szenentext lesen."""
    f = lambda L: next((k for k, p in L if re.search(p, text, re.I)), None)
    return f(SIZES), f(ANGLES)


def shots(P):
    """Hinweise, wenn Panels einer Seite nicht wie Filmschnitte wirken."""
    W = []
    for i, ids in enumerate(pages(P), 1):
        Q = [shot(P.by_id[s].get("prompt", "")) for s in ids]
        no = [str(s) for s, q in zip(ids, Q) if None in q]
        if no:
            W.append(f"Seite {i}: Szene {', '.join(no)} ohne klare Einstellung und Kamerawinkel (z. B. 'close-up, low angle')")
        for a, b, s, t in zip(Q, Q[1:], ids, ids[1:]):
            if None not in a and a == b:
                W.append(f"Seite {i}: Szene {s} und {t} haben dieselbe Kamera ({a[0]}, {a[1]})")
        if len(ids) > 2 and not no and (len({q[0] for q in Q}) < 3 or len({q[1] for q in Q}) < 3):
            W.append(f"Seite {i}: mindestens drei verschiedene Einstellungen und drei verschiedene Winkel mischen")
    return W


def page_prompt(P, ids, lay=None):
    """Liefert den Prompt der Seite und ob das Besetzungsblatt dazugehoert."""
    S = [P.by_id[i] for i in ids]
    who = [c for c in P.d.get("cast", []) if any(c["name"].upper() in s["prompt"] for s in S)]
    head = (PAGE.format(len(ids), describe(lay), extremes(lay)) if len(ids) > 1 else SINGLE) + CLEAN + P.d["style"].strip() + " "
    if len(ids) > 1:
        head += ONLY
    if who:                      # nur Figuren dieser Seite nennen, andere tauchen sonst im Bild auf
        head += REF + "CHARACTERS: " + " ".join(f"{c['name'].upper()}: {c['look'].strip()}" for c in who)
    if len(ids) == 1:
        return head + "\nSCENE: " + scene_text(P, S[0]), bool(who)
    return head + "".join(f"\nPANEL {j + 1} ({shape(q)}): {scene_text(P, s)}"
                          for j, (s, q) in enumerate(zip(S, rects(lay)))), bool(who)


def run(P):
    PG = pages(P)
    entry = []
    for i, (ids, lay) in enumerate(zip(PG, page_layouts(P)), 1):
        t, ref = page_prompt(P, ids, lay)
        entry.append(f"### SEITE {i:02d}\nReferenz: {'Besetzungsblatt' if ref else 'keine'}\nPrompt: {t}\n")
    probe = next((i for i, p in enumerate(PG) if len(p) > 1), 0)
    rest = [e for i, e in enumerate(entry) if i != probe]
    out = {"0_Anweisung_fuer_den_Agenten": ORDER}
    if P.d.get("cast"):
        out["1_Besetzungsblatt"] = f"### BESETZUNGSBLATT\nReferenz: keine\nPrompt: {cast_prompt(P)}\n"
    out["2_Probeseite"] = "Erzeuge genau diese eine Comicseite nach der Anweisung.\n\n" + entry[probe]
    for k in range(0, len(rest), 8):
        out[f"3_Seiten_Teil_{k // 8 + 1}"] = "Erzeuge diese Comicseiten nach der Anweisung, der Reihe nach.\n\n" + "\n".join(rest[k:k + 8])
    if P.d.get("cover"):
        out["4_Startbild"] = ("Erzeuge dieses eine Bild. Es ist als einziges keine Comicseite mit Panels.\n\n"
                              f"### STARTBILD\nReferenz: {'Besetzungsblatt' if P.d.get('cast') else 'keine'}\nPrompt: {cover.prompt(P)}\n")
    for old in glob.glob(P.path("work", "flow", "*.txt")):
        os.remove(old)
    for k, v in out.items():     # BOM und CRLF: oeffnet sich auch im Windows-Editor richtig
        with open(P.out("work", "flow", k + ".txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
            f.write(v)
    print(f"{len(P.scenes)} Szenen auf {len(PG)} Seiten, also {len(PG)} Bilder"
          + (" + Besetzungsblatt" if P.d.get("cast") else "") + (" + Startbild" if P.d.get("cover") else "")
          + f" -> work/flow/, laengster Seitenprompt {max(map(len, entry))} Zeichen")
