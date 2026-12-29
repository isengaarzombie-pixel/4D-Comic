# Bilder mit Google Flow und Nano Banana 3

**Ein erzeugtes Bild ist eine ganze Comicseite mit mehreren, ungleich großen Panels,** meist 4 oder 5. Jede Szene des Films ist ein Panel. Ein Film mit 63 Szenen braucht so rund 15 Bilder statt 63. Das spart Guthaben und Tageslimit, und die Seiten sehen aus wie ein Comic. Einzelne Bilder sind nur das Besetzungsblatt und das Startbild.

## Wer macht was

Der Nutzer erzeugt die Bilder selbst in Google Flow, mit deinen fertigen Texten. Du schreibst Prompts, prüfst und formulierst Korrekturen. Bediene Flow nicht per Skript oder Browsersteuerung: Flow kann das als ungewöhnliche Aktivität melden. Kommt so eine Meldung, nicht umgehen, sondern aufhören und den Nutzer entscheiden lassen.

`python -m comic4d prompts PROJEKT` schreibt nach `work/flow/`:

| Datei | Wofür |
|---|---|
| `0_Anweisung_fuer_den_Agenten.txt` | Regeln für den Agenten in Flow: eine Seite je Eintrag, nie in Einzelbilder zerlegen, keine Varianten, Namen, Referenz |
| `1_Besetzungsblatt.txt` | zuerst, allein |
| `2_Probeseite.txt` | eine einzige Comicseite zum Prüfen |
| `3_Seiten_Teil_1.txt` … | die übrigen Seiten, höchstens acht je Datei |
| `4_Startbild.txt` | siehe [08-startbild.md](08-startbild.md) |

## Reihenfolge

1. Der Nutzer legt in Flow ein Projekt an, Modell **Nano Banana 3**, Querformat **16:9**, 2K, **eine** Ausgabe je Prompt, und gibt dem Agenten die Anweisung.
2. **Besetzungsblatt** erzeugen lassen und gemeinsam ansehen. Hier entscheidet sich auch, wie groß die Figuren zueinander sind. Soll eine Figur riesig wirken, muss man es schon hier sehen.
3. **Probeseite** erzeugen lassen. Prüfen: genau die richtige Zahl Panels? Deutlich ungleich groß? In jedem Panel eine andere Kamera? Gerade, helle, leere Stege? Ragt nichts über einen Rahmen? Figuren und Stil richtig? Schneide sie mit `panels`. Stimmt etwas nicht, zuerst Prompt oder Stil ändern, nicht den Rest bestellen.
4. **Alle übrigen Seiten**, dann das Startbild.

Ist das Limit erreicht, nennt der Agent die fehlenden Seiten. Warten, oft bis zum nächsten Tag, und in der Pause Ton und Schnitt machen. Kontingente und Preise ändern sich: im Zweifel auf der Hilfeseite von Flow nachsehen, bevor du dem Nutzer eine Zahl nennst.

## Seite wie eine Filmszene bauen

Vier gleich große Panels mit derselben Halbtotalen sind keine Comicseite, sondern vier Einzelbilder. Zwei Dinge machen den Unterschied:

**1. Ungleich große Panels.** Größe ist Gewicht. Das wichtigste Bild der Seite bekommt das größte Panel, mindestens doppelt so viel Fläche wie das kleinste. Hohe Panels für Türme, Riesen, Stürze; sehr breite für Landschaft, Menge, Bewegung; kleine für ein Detail oder eine Reaktion. Eine Pointe steht gern groß am Schluss der Seite. Zwei Seiten hintereinander nie gleich aufteilen.

Die Aufteilung steht unter `pages` in `project.json`, als Vorlage oder als eigener Schnittbaum:

```json
"pages": [
  {"scenes": [1, 2, 3, 4], "layout": "auftakt4"},
  {"scenes": [5, 6, 7, 8, 9], "layout": {"rows": [[0.58, {"cols": [[0.68], [0.32]]}], [0.42, {"cols": [[0.26], [0.44], [0.30]]}]]}}
]
```

`rows` sind Reihen von oben nach unten, `cols` Spalten von links nach rechts, die Zahl ist der Anteil, dahinter steht wahlweise die weitere Teilung. Gelesen wird in genau dieser Reihenfolge. Nur gerade, durchgehende Stege, keine schrägen Panels. In `scenes` stehen die Szenen in Baumreihenfolge; bei versetzten Spalten darf sie von der Erzählreihenfolge abweichen, solange alle Szenen auf derselben Seite bleiben.

| Vorlage | Wofür |
|---|---|
| `auftakt3`, `auftakt4`, `auftakt5`, `auftakt6` | großes Bild oben: Ort einführen, neuer Abschnitt |
| `saeule3`, `saeule4`, `blick4`, `mitte5` | ein hohes Panel: Größe, Tiefe, jemand steht allein da |
| `held5` | großes Panel links oben, Reaktionen daneben |
| `pointe4`, `pointe5`, `pointe6` | großes Bild am Schluss: Pointe, Enthüllung |

Ohne `pages` wechselt das Werkzeug die Vorlagen selbst ab. Besser ist es, bewusst zu wählen.

**2. Wechselnde Kamera, wie Schnitte im Film.** Jedes Panel hat eine andere Einstellung **und** einen anderen Winkel als das davor. Auf jeder Seite kommen mindestens drei Einstellungen und drei Winkel vor.

- Einstellungen: *wide shot, medium shot, close-up, extreme close-up*
- Winkel: *low angle, worm's-eye view, high angle, bird's-eye view, over the shoulder, from behind, POV, side view, dutch angle, eye level*
- Bewährte Folgen: Totale von oben, dann Nahaufnahme von unten, dann über die Schulter, dann das Detail. Oder Aktion, Gegenschuss auf das Gesicht, Folge in der Totalen.
- Der Winkel sagt etwas: von unten mächtig oder größenwahnsinnig, von oben klein und verloren, *POV* zieht uns hinein, schräg heißt, dass etwas nicht stimmt.
- Blickrichtung halten: Wer im Gespräch links steht, bleibt über die Schnitte hinweg links.
- Vordergrund, Mitte und Hintergrund nutzen: Eine Schulter oder ein Ast vorn gibt Tiefe.

`check` meldet Seiten mit fast gleich großen Panels, Szenen ohne klare Kamera und Wiederholungen. Im Film kannst du den Wechsel auch hart schneiden, siehe [04-kamera-und-blasen.md](04-kamera-und-blasen.md).

## Prompts

Das Werkzeug setzt jeden Seitenprompt zusammen: Panelaufteilung, Stil, Hinweis zur Referenz, die Figuren dieser Seite, dann die Panels einzeln mit Lage, Form, Größe, den Szenentexten und festen Merkmalen. Für die Szenentexte gilt:

- Mit Einstellung **und** Winkel beginnen: `extreme close-up, low angle, …`. Nie zweimal hintereinander dieselbe Kombination.
- Genau **ein** Moment je Panel. Wer, was, womit, wo, welches Licht. Kurz halten: Vier oder fünf Beschreibungen teilen sich einen Prompt.
- Das Wichtige in die Mitte. Beim Schneiden und Einpassen geht am Rand etwas verloren.
- **Nur Figuren nennen, die im Panel zu sehen sind,** auch nicht als Vergleich („größer als RUTH“), sonst tauchen sie im Bild auf.
- Größe an Dingen im Bild festmachen: „a grown man reaches only up to his belt“. „Huge“ allein bewirkt wenig.
- Figuren mit ihrem Namen in GROSSBUCHSTABEN wie im Besetzungsblatt.
- Gegenstände und Orte bei jedem Auftreten gleich benennen und beschreiben.
- Uniformen, Autos, Telefone, Steckdosen: Land und Jahrzehnt dazuschreiben. Sonst kommt meist die amerikanische Variante.
- Figur, die allein ist: „nobody else in the picture“. Falsche Kopfbedeckung vermeiden: „bare head, no hat“.
- Platz für Sprechblasen lassen: „calm dark wall in the upper left“.
- Text im Bild weglassen. Schilder kommen später scharf und richtig geschrieben über `signs` hinein.

## Seiten ablegen und schneiden

Der Nutzer lädt die Originale in voller Größe herunter und legt sie nach `PROJEKT/pages/`, benannt `SEITE 01`, `SEITE 02` und so weiter (jpg, png oder webp).

```
python -m comic4d panels PROJEKT
```

sucht die Stege und schreibt jedes Panel nach `images/01.jpg`, `02.jpg` … Findet es die erwartete Aufteilung nicht, schneidet es diese Seite nicht und sagt, woran es liegt. Ist die Seite gut und nur anders aufgeteilt als bestellt, trage die tatsächliche Aufteilung unter `layout` ein und schneide noch einmal, das spart eine Seite. Sonst neu erzeugen lassen. Flow hält die Anteile nur ungefähr ein. Das macht nichts: `panels` misst die gezeichneten Größen, und der Film übernimmt sie, damit keine Köpfe abgeschnitten werden.

Hat nur ein Panel keinen Rahmen oder sind Stege versetzt, die Seite aber sonst gut, gib die Panels bei dieser Seite von Hand an, in der Reihenfolge von `scenes`, je `[links, oben, rechts, unten]` als Anteile der Seite: `"boxes": [[0.03, 0.05, 0.33, 0.96], …]`. Das `layout` soll dabei ungefähr dazu passen.

Das Werkzeug erkennt nicht jeden Fehler, sieh dir deshalb die Schnittkanten bei der Einzelprüfung mit an.

Ein Panel hat weniger Bildpunkte als ein eigenes Bild: Bei einer 2K-Seite (rund 2700 breit) hat eins mit halber Seitenbreite rund 1300, eins mit einem Viertel nur rund 650. `panels` warnt, wenn die Seite kleiner als 2K ankommt; dann in der höchsten Auflösung neu herunterladen, nicht neu erzeugen. Deshalb die Kamera ruhig halten (siehe [04-kamera-und-blasen.md](04-kamera-und-blasen.md)) und feine Einzelheiten nicht in die kleinen Panels legen.

## Jedes Panel einzeln prüfen

`python -m comic4d review PROJEKT` legt das nächste offene Panel groß nach `work/review/`. Sieh **wirklich** hin, bevor du urteilst. Die ganze Seite anzusehen ersetzt das nicht. Bei Händen, Gesichtern und Einzelheiten zusätzlich hineinzoomen. Lies dabei den Sprechtext der Szene, nicht nur den Prompt: Der Prompt kann selbst falsch sein.

| Prüfen | Typische Fehler |
|---|---|
| Kamera | Einstellung oder Winkel nicht wie bestellt, sieht aus wie das Panel davor |
| Szene | falscher Moment, wichtiger Gegenstand fehlt, eine Person zu viel |
| Figur | Haarfarbe, Bart, Brille, Kleidung, Alter abweichend; Figur zu klein oder zu groß neben den anderen; Hauptfigur doppelt im Bild |
| Anatomie | sechs Finger, dritter Arm, Hand falsch herum, schiefe Augen, zu viele Zähne |
| Logik | Headset am heimischen Küchentisch, falsche Polizeiuniform, Tag statt Nacht, Glas in beiden Händen |
| Anschluss | Mantel war eben noch zerrissen, Wunde auf der anderen Seite, Tür plötzlich offen |
| Schrift | erfundene Wörter, Sprechblasen, Signatur, Reste von Rahmen oder Steg |
| Stil | fotorealistisch, andere Strichstärke, andere Farbwelt |
| Lesbarkeit | Gesicht im Schwarz verschwunden, kein Platz für die Blase |
| Verwechslung | zwei Nebenfiguren sehen aus wie dieselbe Person |

Sei streng. Ein Fehler, der dir auffällt, fällt bei 13 Sekunden Standzeit jedem auf. Trage das Ergebnis ein:

```
python -m comic4d review PROJEKT 7 fix "Headset passt nicht in die Wohnung"
python -m comic4d review PROJEKT 7 ok
```

Die Freigabe merkt sich die Bilddatei. Wird eine Seite ersetzt, müssen alle ihre Panels neu geprüft werden: Der Bildeditor verändert manchmal auch das, was bleiben sollte.

## Fehler im Flow-Bildeditor korrigieren

Du schreibst die Anweisung, der Nutzer führt sie aus. Sammle die Fehler, damit er nicht für jede Kleinigkeit einzeln kommt, und nenne zu jeder Seite Name, Panel und den fertigen englischen Text.

1. Seite in der Projektübersicht anklicken, die Bearbeitungsansicht öffnet sich.
2. Unten steht „Was möchten Sie ändern?“, daneben das Modell. Es muss dasselbe sein wie beim Erzeugen.
3. Korrektur auf Englisch eingeben, **nur eine Sache je Durchgang**, das Panel nennen und dazusagen, was bleibt. Jeder Text beginnt mit `In the top right panel only:` und endet mit `Keep all other panels, frames and gutters exactly unchanged.` Dazwischen zum Beispiel:
   - `Fix the left hand: exactly five fingers, natural grip on the lamp. Keep everything else unchanged: same pose, face, colours, line work and framing.`
   - `Remove the headset from her head, show her hair instead. Keep everything else unchanged.`
   - `Change his cap to a bare head with short grey hair. Keep face, coat, light and background unchanged.`
   - `Remove all lettering from the wall, continue the plaster texture. Keep everything else unchanged.`
   - `Lighten his face slightly so the eyes are readable. Keep the dark mood and everything else unchanged.`
4. Stimmt die Figur nicht, über „+“ das Besetzungsblatt anhängen: `Match RUTH to the reference sheet: short black hair, mustard sweater. Keep pose, room and light unchanged.`
5. Pfeil drücken, warten, neue Seite nach `pages/` legen (die alte ersetzen), `panels` laufen lassen, Ergebnis **wieder groß prüfen**: Fehler weg? Neuer Fehler dazugekommen? Stil gehalten?
6. Schlechter geworden: über das Verlaufssymbol oben rechts zur besseren Fassung zurück und die Anweisung genauer fassen.
7. Gut: Szene freigeben.

Korrekturen zählen beim Kontingent mit. Die Seite neu erzeugen statt korrigieren, wenn die Panelaufteilung falsch ist, wenn Bildaufbau oder Moment falsch sind, mehrere große Fehler zusammenkommen oder drei Korrekturen nichts gebracht haben. Jede Bearbeitung kostet etwas Schärfe, also nicht zehnmal am selben Bild flicken.

Beschriftung und Symbole können sich ändern. Sieht die Seite anders aus, lass dir vom Nutzer ein Bildschirmfoto schicken.

## Anderes Bildwerkzeug

Will der Nutzer etwas anderes, gelten ganze Comicseiten, Probeseite, Prompts, Einzelprüfung und Freigabe genauso. Korrigiert wird mit der Bearbeitungsfunktion dieses Werkzeugs, sonst durch Neuerzeugen. Ergebnis immer: Seiten in 16:9, möglichst 2700 oder mehr Bildpunkte breit, `pages/SEITE 01.jpg` und so weiter.
