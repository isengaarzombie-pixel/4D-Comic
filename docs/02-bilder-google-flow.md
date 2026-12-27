# Bilder mit Google Flow und Nano Banana 3

Du brauchst einen Browser, den du steuern kannst und in dem der Nutzer bei Google angemeldet ist. Anmelden muss er sich selbst. Hast du keinen, gib ihm `work/prompts.md` zum Einfügen und lass dir die Bilder schicken. Prüfen musst du sie trotzdem einzeln.

## Einrichten

- flow.google.com, neues Projekt, Modell **Nano Banana 3**, Querformat **16:9**, **eine** Ausgabe je Prompt.
- Gemessene Originale: 2720 × 1530. Das reicht für Kamerafahrten bis etwa Zoom 1,35.
- Besetzungsblatt (Prompt 0) zuerst erzeugen und umbenennen, damit es in der Auswahl zu finden ist.

## Prompts

Das Werkzeug setzt jeden Prompt zusammen: Format, Stil, Hinweis zur Referenz, Szene, feste Merkmale der Figuren. Für die Szenentexte gilt:

- Mit der Einstellung beginnen: *wide shot, medium shot, extreme close-up, low angle, over the shoulder*. Einstellungen abwechseln.
- Genau **ein** Moment je Bild. Wer, was, womit, wo, welches Licht.
- Figuren mit ihrem Namen in GROSSBUCHSTABEN wie im Besetzungsblatt.
- Gegenstände und Orte bei jedem Auftreten gleich benennen und beschreiben.
- Uniformen, Autos, Telefone, Steckdosen: Land und Jahrzehnt dazuschreiben. Sonst kommt meist die amerikanische Variante.
- Figur, die allein ist: „nobody else in the picture“. Falsche Kopfbedeckung vermeiden: „bare head, no hat“.
- Platz für Sprechblasen lassen: „calm dark wall in the upper left“.
- Text im Bild weglassen. Schilder kommen später scharf und richtig geschrieben über `signs` hinein.

## Erzeugen

`tools/flow_helper.js` nimmt dir Tipparbeit ab: Prompt einfügen, Besetzungsblatt anhängen, Bilder zuordnen, einzeln groß zeigen, am Ende alles in einer tar-Datei speichern. Ablauf je Bild:

1. „+“ im Eingabefeld echt anklicken
2. `await F4.fill('7')`, Rückgabe lesen: Zeichenzahl richtig, Referenz angehängt?
3. Eingabetaste, vier bis fünf Sekunden warten

Drei oder vier Bilder am Stück, dann nachsehen. „Fehlgeschlagen“ mit Hinweis auf das Nutzungslimit heißt warten, oft bis zum nächsten Tag. Plane bei 50 und mehr Szenen zwei Tage ein und mach in der Pause Ton und Schnitt.

## Jedes Bild einzeln prüfen

`F4.show([7])` zeigt ein Bild groß. Mach ein Bildschirmfoto und sieh **wirklich** hin, bevor du urteilst. Bei Händen, Gesichtern und Einzelheiten zusätzlich hineinzoomen. Lies dabei den Sprechtext der Szene, nicht nur den Prompt: Der Prompt kann selbst falsch sein.

| Prüfen | Typische Fehler |
|---|---|
| Szene | falscher Moment, wichtiger Gegenstand fehlt, eine Person zu viel |
| Figur | Haarfarbe, Bart, Brille, Kleidung, Alter abweichend; Hauptfigur doppelt im Bild |
| Anatomie | sechs Finger, dritter Arm, Hand falsch herum, schiefe Augen, zu viele Zähne |
| Logik | Headset am heimischen Küchentisch, falsche Polizeiuniform, Tag statt Nacht, Glas in beiden Händen |
| Anschluss | Mantel war eben noch zerrissen, Wunde auf der anderen Seite, Tür plötzlich offen |
| Schrift | erfundene Wörter, Sprechblasen, Rahmen, Papierrand, Signatur |
| Stil | fotorealistisch, andere Strichstärke, andere Farbwelt |
| Lesbarkeit | Gesicht im Schwarz verschwunden, kein Platz für die Blase |
| Verwechslung | zwei Nebenfiguren sehen aus wie dieselbe Person |

Sei streng. Ein Fehler, der dir auffällt, fällt bei 13 Sekunden Standzeit jedem auf. Trage das Ergebnis ein:

```
python -m comic4d review PROJEKT 7 fix "Headset passt nicht in die Wohnung"
python -m comic4d review PROJEKT 7 ok
```

Die Freigabe merkt sich die Bilddatei. Wird sie später ausgetauscht, muss das Bild neu geprüft werden.

## Fehler im Flow-Bildeditor korrigieren

1. Bild in der Projektübersicht anklicken, die Bearbeitungsansicht öffnet sich.
2. Unten steht „Was möchten Sie ändern?“, daneben das Modell. Es muss dasselbe sein wie beim Erzeugen.
3. Korrektur auf Englisch eingeben, **nur eine Sache je Durchgang**, und dazusagen, was bleibt:
   - `Fix the left hand: exactly five fingers, natural grip on the lamp. Keep everything else unchanged: same pose, face, colours, line work and framing.`
   - `Remove the headset from her head, show her hair instead. Keep everything else unchanged.`
   - `Change his cap to a bare head with short grey hair. Keep face, coat, light and background unchanged.`
   - `Remove all lettering from the wall, continue the plaster texture. Keep everything else unchanged.`
   - `Lighten his face slightly so the eyes are readable. Keep the dark mood and everything else unchanged.`
4. Stimmt die Figur nicht, über „+“ das Besetzungsblatt anhängen: `Match RUTH to the reference sheet: short black hair, mustard sweater. Keep pose, room and light unchanged.`
5. Pfeil drücken, warten, Ergebnis **wieder groß prüfen**: Fehler weg? Neuer Fehler dazugekommen? Stil gehalten?
6. Schlechter geworden: über das Verlaufssymbol oben rechts zur besseren Fassung zurück und die Anweisung genauer fassen.
7. Gut: Häkchen oben rechts, Szene freigeben.

Korrekturen zählen beim Kontingent mit. Neu erzeugen statt korrigieren, wenn Bildaufbau oder Moment falsch sind, mehrere große Fehler zusammenkommen oder drei Korrekturen nichts gebracht haben. Jede Bearbeitung kostet etwas Schärfe, also nicht zehnmal am selben Bild flicken.

Beschriftung und Symbole können sich ändern. Sieht die Seite anders aus, richte dich nach dem Bildschirmfoto.

## Speichern

Erst wenn alle Bilder freigegeben sind: `await F4.map([...])`, mit `F4.show([1,2,3,4])` die Zuordnung kontrollieren, dann `await F4.pack()`. Den eingeblendeten Link echt anklicken. Beim Nutzer erscheint „Speichern unter“, und das kann nur er bestätigen. Bitte ihn deshalb **einmal** am Ende darum statt für jedes Bild. Die tar-Datei nach `PROJEKT/images/` entpacken und `check --images` laufen lassen.

## Nano Banana 3 über ElevenLabs

Hat der ElevenLabs-Connector ein Bildwerkzeug (`creative_generate_image`, Modell `gemini-nano-banana-3`), ist das ein zweiter Weg zum selben Modell. Er läuft ohne Browser und ohne „Speichern unter“, kostet aber ElevenLabs-Guthaben. Für einzelne Bilder wie das Startbild ist er ideal. Vor einer ganzen Bilderreihe mit `estimate_only` den Preis ermitteln und **den Nutzer fragen**. Das Besetzungsblatt oder das zu korrigierende Bild wird mit `connect_from` angehängt. Prüfliste und Freigabe gelten genauso.

## Anderes Bildwerkzeug

Will der Nutzer etwas anderes, gelten Prompts, Einzelprüfung und Freigabe genauso. Korrigiert wird mit der Bearbeitungsfunktion dieses Werkzeugs, sonst durch Neuerzeugen. Ergebnis immer: 16:9, mindestens 1920 breit, `images/01.jpg` und so weiter.
