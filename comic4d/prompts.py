"""Bildprompts aus Stil, Figuren und Szenen zusammensetzen."""
import json
from . import cover

BASE = ("One single full-bleed comic illustration, landscape 16:9, no panel borders, no text, no lettering, "
        "no speech balloons, no caption boxes. ")
REF = "Use the reference sheet only for the look of the characters, never copy its layout. "


def cast_prompt(P):
    C = P.d.get("cast", [])
    L = " ".join(f"{i + 1}) {c['name'].upper()}: {c['look']}" for i, c in enumerate(C))
    return (f"Character cast sheet, landscape 16:9, clean plain paper background, {len(C)} characters side by side, "
            f"full body, plus one large head portrait above each of them. {P.d['style']} "
            f"A small hand-lettered name below each figure. {L}")


def scene_prompt(P, s):
    t = BASE + P.d["style"].strip() + " " + REF + "SCENE: " + s["prompt"].strip()
    for c in P.d.get("cast", []):
        if c.get("keep") and c["name"].upper() in s["prompt"] and not s.get("no_keep"):
            t += " " + c["keep"].strip()
    return t


def run(P):
    out = {"0": cast_prompt(P)} if P.d.get("cast") else {}
    out.update({str(s["id"]): scene_prompt(P, s) for s in P.scenes})
    if P.d.get("cover"):
        out["cover"] = cover.prompt(P)
    P.save("prompts.json", out)
    with open(P.out("work", "prompts.md"), "w", encoding="utf-8") as f:
        for k, v in out.items():
            f.write(f"## {dict([('0', 'Besetzungsblatt'), ('cover', 'Startbild')]).get(k, 'Szene ' + k)}\n\n{v}\n\n")
    print(f"{len(out)} Prompts -> work/prompts.md und work/prompts.json, laengster {max(map(len, out.values()))} Zeichen")
