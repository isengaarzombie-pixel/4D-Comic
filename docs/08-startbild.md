# Startbild und Vorspann

Jeder Film beginnt mit einem Foto: ein Stapel alter Comichefte auf einem Holztisch, auf dem obersten Heft steht **4D COMIC** und darunter der Titel des Films. Die Kamera fährt darauf zu, der Umschlag klappt auf, und durch die Seite geht es ohne Schnitt in die erste Szene. Das Bild ist zugleich das ideale Vorschaubild für YouTube und erscheint am Schluss der Shorts im gezeichneten Handy.

## Angaben in `project.json`

```json
"cover": {
  "tagline": "ER HÖRT JEDEN ATEMZUG ...",
  "illustration": "a lone detective in a brown fedora stands before a black manor house, a dripping coat on a hook reaches for him with a bony hand",
  "corners": [[0.317, 0.097], [0.672, 0.069], [0.697, 0.913], [0.336, 0.934]],
  "sfx": "flip"
}
```

| Feld | Bedeutung |
|---|---|
| `illustration` | Titelzeichnung auf Englisch: ein Moment, der neugierig macht und das Ende nicht verrät |
| `tagline` | kurze Zeile auf dem Papierstreifen, in der Sprache des Films |
| `corners` | Ecken des obersten Hefts: links oben, rechts oben, rechts unten, links unten, Anteile 0 bis 1 |
| `sfx` | Geräusch des Umblätterns (steht schon in der Vorlage) |
| wahlweise | `masthead` (sonst „4D COMIC“), `border`, `lettering`, `ornament`, `gain`, `image` (sonst `images/cover.jpg`) |

`lettering`, `border` und `ornament` an das Genre anpassen: tropfende Buchstaben passen zu Horror, nicht zu einem Kinderbuch oder Krimi.

## Ablauf

1. Titel mit dem Nutzer festlegen, **in der Sprache des Films**.
2. `prompts` schreibt den fertigen Prompt unter „Startbild“. Er liegt in `work/flow/4_Startbild.txt`. Der Nutzer erzeugt ihn in Google Flow mit Nano Banana 3, 16:9, in der höchsten verfügbaren Auflösung, denn die Kamera fährt nah heran.
3. Einzeln prüfen: `python -m comic4d review PROJEKT cover ok` oder `fix "Grund"`. **Jeden Buchstaben mitlesen**, auch Umlaute, und nachsehen, ob die Hauptfigur wie im Besetzungsblatt aussieht. Liegt das oberste Heft ganz im Bild, mit dem Rücken links?
4. Nach `images/cover.jpg` speichern und die vier Ecken am Bild ablesen: groß ansehen, Pixel notieren, durch Breite und Höhe teilen.
5. `python -m comic4d still PROJEKT 1.5 3 3.4 4.3` zeigt die wichtigen Momente. Steht der Umschlag beim Aufklappen schief oder bleibt ein Rand stehen, stimmen die Ecken nicht.

## Zweite Sprachfassung

Nicht neu erzeugen, sondern das erste Bild im Flow-Bildeditor bearbeiten lassen, dann gehören beide zusammen: `Edit this photo. Change only the title to "...", the text on the paper strip to "..." and the detective to ... Keep everything else exactly unchanged.` Die Ecken bleiben gleich.
