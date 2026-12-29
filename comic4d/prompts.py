"""Bildprompts aus Stil, Figuren und Szenen zusammensetzen: ein Prompt je Comicseite, nie einer je Panel."""
import glob, os
from . import cover
from .layout import pages

GRID = {
    4: ("exactly 4 separate rectangular panels of equal size in a grid of 2 rows with 2 panels each",
        ["top left", "top right", "bottom left", "bottom right"]),
    5: ("exactly 5 separate rectangular panels in 2 rows: the top row is 60 percent of the page height and has 2 panels of "
        "equal width, the bottom row is 40 percent of the page height and has 3 panels of equal width",
        ["top left", "top right", "bottom left", "bottom centre", "bottom right"])}
PAGE = ("Draw one complete comic book page, landscape 16:9, divided into {}. Every panel has a black hand-inked frame, all panels "
        "are separated by straight, even, empty cream-coloured gutters, with an equal cream margin around the page. Nothing "
        "overlaps a frame, no figure reaches into another panel, no merged panels, no extra panels, no insets. Every panel is its "
        "own complete picture of a different moment, with the important things away from the panel edges. ")
SINGLE = "One single full-bleed comic illustration, landscape 16:9, no panel borders. "
CLEAN = "No text, no lettering, no speech balloons, no caption boxes, no panel numbers. "
REF = "Use the reference sheet only for the look and relative size of the characters, never copy its layout or labels. "
ONLY = "Every panel shows only the characters named in its own description. The same character looks identical in all panels. "

ORDER = """Du erzeugst ganze Comicseiten für einen Comicfilm. Halte dich genau an diese Regeln:

1. Bildmodell Nano Banana 3, Querformat 16:9, Auflösung 2K, genau ein Bild pro Eintrag.
2. Jede SEITE ist EIN Bild: eine fertige Comicseite mit mehreren Panels. Zerlege eine Seite niemals in einzelne Bilder pro Panel.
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


def page_prompt(P, ids):
    """Liefert den Prompt der Seite und ob das Besetzungsblatt dazugehoert."""
    S = [P.by_id[i] for i in ids]
    who = [c for c in P.d.get("cast", []) if any(c["name"].upper() in s["prompt"] for s in S)]
    head = (PAGE.format(GRID[len(ids)][0]) if len(ids) > 1 else SINGLE) + CLEAN + P.d["style"].strip() + " "
    if len(ids) > 1:
        head += ONLY
    if who:                      # nur Figuren dieser Seite nennen, andere tauchen sonst im Bild auf
        head += REF + "CHARACTERS: " + " ".join(f"{c['name'].upper()}: {c['look'].strip()}" for c in who)
    if len(ids) == 1:
        return head + "\nSCENE: " + scene_text(P, S[0]), bool(who)
    return head + "".join(f"\nPANEL {j + 1} ({pos}): {scene_text(P, s)}"
                          for j, (s, pos) in enumerate(zip(S, GRID[len(ids)][1]))), bool(who)


def run(P):
    PG = pages(P)
    bad = [p for p in PG if len(p) not in (1, 4, 5)]
    if bad:
        raise SystemExit(f"Eine Seite hat 4 oder 5 Panels, nicht {len(bad[0])}: {bad[0]}")
    entry = []
    for i, ids in enumerate(PG, 1):
        t, ref = page_prompt(P, ids)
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
