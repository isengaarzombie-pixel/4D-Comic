"""python -m comic4d BEFEHL PROJEKTORDNER [...]"""
import json, os, shutil, sys
from .core import Project

HELP = """Befehle in Arbeitsreihenfolge
  init ORDNER          neues Projekt aus der Vorlage anlegen
  check ORDNER         project.json pruefen (mit --images auch die Bilder)
  prompts ORDNER       Bildprompts ausgeben: ein Bild je Comicseite, fertige Textdateien in work/flow
  panels ORDNER        Comicseiten aus pages/ in Einzelpanels schneiden (images/)
  review ORDNER        Bilder einzeln pruefen: review ORDNER 7 ok | review ORDNER 7 fix "Grund"
  library ORDNER       Sound-Bibliothek finden oder anlegen, Vorschlaege: library ORDNER [take KEY=NAME ..|save]
  items ORDNER         Texte fuer Stimme, Geraeusche und Musik ausgeben
  fetch ORDNER DATEI.. gespeicherte ElevenLabs-Antworten auswerten und Audio laden
  cut ORDNER           Sprachaufnahmen auf Szenen schneiden
  schedule ORDNER      Zeitplan berechnen
  mix ORDNER           Ton mischen und mastern
  sheet ORDNER         Kontrollboegen aller Szenen
  still ORDNER SEK..   einzelne Bilder aus dem Film
  render ORDNER        Video rechnen (nur mit freigegebenen Bildern, sonst --entwurf)
  pages ORDNER         Comicseiten und PDF
  qa ORDNER            Abnahme
  shorts ORDNER        drei Hochkant-Shorts: shorts ORDNER [slug] [--bogen]  (--bogen: nur Kontrollbogen)
  build ORDNER         cut, schedule, mix, render, pages, qa, shorts
  demo ORDNER          Testprojekt ohne KI-Dienste erzeugen und bauen"""


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        print(HELP)
        return
    cmd, root, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    if cmd == "init":
        os.makedirs(root, exist_ok=True)
        dst = os.path.join(root, "project.json")
        if os.path.exists(dst):
            raise SystemExit("Dort gibt es schon ein Projekt")
        shutil.copy(os.path.join(os.path.dirname(__file__), "template.json"), dst)
        for k in ("pages", "images"):
            os.makedirs(os.path.join(root, k), exist_ok=True)
        print(dst)
        return
    if cmd == "demo":
        from . import demo
        demo.make(root)
        cmd = "build"
    P = Project(root)
    if cmd in ("check", "build"):
        from . import shorts
        E, W = P.check("--images" in rest or cmd == "build")
        e, w = shorts.check(P)
        E, W = E + e, W + w
        for w in W:
            print("Hinweis:", w)
        for e in E:
            print("FEHLER:", e)
        if E:
            raise SystemExit(1)
        print(f"{len(P.scenes)} Szenen in Ordnung")
        if cmd == "check":
            return
    from . import library, mix, panels, prompts, qa, render, review, schedule, shorts, voice
    if sys.argv[1] == "demo":
        for s in P.scenes:
            review.run(P, [str(s["id"]), "ok"])
        review.run(P, ["cover", "ok"])
    if cmd in ("build", "render", "shorts") and not {"--entwurf", "--bogen"} & set(rest):
        review.gate(P)
    steps = {
        "prompts": lambda: prompts.run(P), "panels": lambda: panels.run(P), "review": lambda: review.run(P, rest), "library": lambda: library.run(P, rest), "items": lambda: voice.items(P), "fetch": lambda: voice.fetch(P, rest),
        "cut": lambda: voice.cut(P), "schedule": lambda: schedule.build(P), "mix": lambda: mix.mix(P),
        "sheet": lambda: render.sheet(P), "still": lambda: render.stills(P, map(float, rest)),
        "render": lambda: render.video(P), "pages": lambda: render.pages(P), "qa": lambda: qa.run(P),
        "shorts": lambda: shorts.run(P, [a for a in rest if a != "--entwurf"] if cmd == "shorts" else []),
        "part": lambda: render.part(P, int(rest[0]), int(rest[1]), rest[2]),
    }
    todo = ["cut", "schedule", "mix", "render", "pages", "qa", "shorts"] if cmd == "build" else [cmd]
    for s in todo:
        if s not in steps:
            raise SystemExit(HELP)
        if len(todo) > 1:
            print(f"--- {s}", flush=True)
        steps[s]()


if __name__ == "__main__":
    main()
