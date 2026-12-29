# 4D-Comic

**Aus einer Storyidee wird ein vertontes Comic-Video. Das LLM führt dich durch.**

Gib einem LLM, das Dateien und Programme benutzen kann (z. B. Claude), dieses Repo und schreib:

> Nutze das Repo 4D-Comic und mach mit mir ein Comic-Video.

Es fragt dich nach deiner Idee, klärt mit zwei Probeszenen Ton und Humor, entwickelt daraus ein Skript, lässt dich den Stil wählen und baut dann den Film: gezeichnete Comicseiten mit mehreren Panels, ein Vorspann, in dem ein altes Comicheft mit deinem Titel aufklappt, eine Kamera, die ruhig über eine Comicwand fliegt, eine eigene Stimme für jede Figur, passgenaue Geräusche und Musik je Akt. Dazu bekommst du **drei Hochkant-Shorts** von je rund 15 Sekunden mit den spannendsten Stellen und einem animierten Hinweis auf den ganzen Film sowie die Comicseiten als Bilder und PDF. **Untertitel gibt es keine.**

## So läuft es ab

| | Schritt | Was du tust |
|---|---|---|
| 1 | Storyidee | einen Satz erzählen |
| 2 | Zielgruppe und Humor, dann Skript | Probeszenen und Skript lesen, Änderungen sagen, freigeben |
| 3 | Stil, Bildquelle, Stimmen | auswählen |
| 4 | Besetzungsblatt | Figuren kurz absegnen |
| 5 | Comicseiten in Google Flow mit Nano Banana 3 | fertige Prompts einfügen, erst eine Probeseite, dann den Rest, Bilder herunterladen |
| 6 | Stimmen, Geräusche, Musik über ElevenLabs | nichts |
| 7 | Schnitt, Ton, Abnahme | ansehen und anhören |
| 8 | drei Shorts im Hochformat | aussuchen, wann du sie postest |

**Jedes erzeugte Bild ist eine ganze Comicseite** mit mehreren, unterschiedlich großen Panels, nie ein Bild pro Panel. Das spart Guthaben. Jedes Panel hat eine eigene Kameraperspektive, damit der Wechsel wie ein Filmschnitt wirkt. Das Werkzeug schneidet die Seiten danach selbst in Panels.

**Jedes Panel wird einzeln geprüft.** Das LLM sieht sich jedes Panel groß an, vergleicht es mit der Szene und sucht nach Fehlern wie überzähligen Fingern, falscher Kleidung oder Gegenständen, die nicht hingehören. Für alles, was nicht stimmt, schreibt es dir eine fertige Korrektur für den Bildeditor von Google Flow. Solange ein Panel nicht freigegeben ist, wird kein Film gerechnet.

## Was du brauchst

- ein LLM mit Dateizugriff und Kommandozeile, keine Browsersteuerung nötig
- den **ElevenLabs-MCP-Connector**, verbunden mit deinem Konto (kein API-Schlüssel nötig)
- ein Google-Konto mit Zugang zu **Google Flow**; ein anderes Bildwerkzeug geht auch
- Python 3.10 oder neuer, `ffmpeg` und `curl`

**Sound-Bibliothek:** Geräusche, Atmosphären und Musik landen nach jedem Film in einem Ordner „Sound Bibliothek“ auf deinem Rechner, mit Übersicht zum Suchen und Anhören. Beim nächsten Film sucht das LLM zuerst dort und erzeugt nur, was fehlt. Gibt es noch keine Bibliothek, legt es eine an. Deine Sounds werden nicht in dieses Repo hochgeladen.

Bilder und Stimmen verbrauchen das Kontingent deiner Konten. Flow hat ein Nutzungslimit: Ein Film mit 60 Szenen braucht rund 15 Seiten, dazu Korrekturen.

## Ohne KI-Dienste ausprobieren

```
pip install -r requirements.txt
python -m comic4d demo demo
```

Baut in wenigen Minuten ein kurzes Testvideo mit Platzhalterbildern und Testtönen in `demo/out`.

## Aufbau

| | |
|---|---|
| [`SKILL.md`](SKILL.md) | Ablauf und Regeln für das LLM |
| [`docs/`](docs) | Skript, Bilder, Ton, Kamera, Abnahme, Shorts, Startbild, Sound-Bibliothek, alle Felder der Projektdatei |
| [`comic4d/`](comic4d) | das Werkzeug: Seitenprompts, Panelschnitt, Bildabnahme, Schnitt, Zeitplan, Mischung, Rendern, Prüfung |

Ausgabe: 1920 × 1080, Shorts 1080 × 1920, 30 Bilder je Sekunde, H.264, rund −14 LUFS.

Schriften: Bangers und Comic Neue, SIL Open Font License, Lizenztexte in `comic4d/fonts`.

---

**English:** 4D-Comic lets an LLM guide you from a one-line story idea to a finished, fully voiced comic video. It interviews you, settles tone and humour with two sample scenes, writes the script and prepares prompts for whole comic pages with several panels of different sizes and camera angles, which you run in Google Flow (Nano Banana 3). It cuts the pages into panels, inspects every panel one by one and writes corrections for Flow's image editor, generates voices, effects and music through the ElevenLabs MCP connector, then edits, mixes and renders. Every film also gets three vertical shorts of about 15 seconds, rebuilt from the same material. Sounds are kept in a local library and reused in the next film. No subtitles. The instructions are in German; the LLM talks to you in your language. Start with `SKILL.md`.
