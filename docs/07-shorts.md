# Shorts

Zu jedem Film gehören **drei Shorts, je rund 15 Sekunden, 1080 × 1920**. Sie werden aus demselben Material neu gebaut, nicht aus dem fertigen Video herausgeschnitten: Im Hochformat wäre das nur ein schmaler Streifen mit abgeschnittenen Sprechblasen, und die Musik bräche mitten im Takt ab. Neue Bilder oder Stimmen sind nicht nötig, es kostet also kein weiteres Guthaben.

## Stellen auswählen

Lies das ganze Skript und such drei Stellen mit unterschiedlichem Reiz, zum Beispiel ein Rätsel, einen Schreck und einen Satz, der einen Dialog kippt.

- **Der erste Satz muss ohne Vorwissen verständlich sein** und sofort eine Frage auslösen. Keine Begrüßung, keine Einleitung, kein Titel.
- **Am stärksten Punkt aufhören.** Den Satz, der das Rätsel auflöst, weglassen: „Dann verrutschte sein Gesicht.“ und Schluss.
- **Das Ende des Films nie verraten**, die große Wendung auch nicht.
- Drei verschiedene Szenenfolgen, möglichst aus verschiedenen Teilen des Films.
- 35 bis 45 gesprochene Wörter, 12 bis 18 Sekunden. Zu lang: ganze Sätze streichen, nicht schneller abspielen.
- Prüfe den gekürzten Text laut als eigenen kleinen Text: Hat jedes „er“, „sie“, „darin“ noch einen Bezug?

## Aufbau in `project.json`

```json
"shorts": [{
  "slug": "ich_hoere_nur_sie_atmen",
  "music": 3, "music_from": 50, "tail": 1.4,
  "beats": [
    {"scene": 34, "line": 2,
     "shots": [{"from": [0.3, 0.45], "to": [0.33, 0.42], "zoom": [1.15, 1.45]}],
     "balloon": {"x": 0.5, "y": 0.17, "w": 0.8, "tail": [0.27, 0.42]}},
    {"scene": 35, "from": "Dann", "to": "Gesicht",
     "shots": [{"at": "@verrutschte-0.05", "cut": "hard", "shake": 0, "from": [0.5, 0.4], "zoom": [1, 1.3]}],
     "sfx": [{"clip": "faceslip", "at": "@verrutschte"}]}
  ]}]
```

| Feld | Bedeutung |
|---|---|
| `music`, `music_from` | Musikstück (Akt) und Startsekunde darin; eine Stelle wählen, die schon läuft |
| `tail` | Sekunden nach dem letzten Wort |
| `beats` | gesprochene Teile der Reihe nach: `scene`, `line` (ab 0) |
| `from`, `to` im Schritt | erstes und letztes Wort, wenn nicht die ganze Zeile. `Ich#2` meint das zweite „Ich“ der Zeile. Geschnitten wird in der Sprechpause daneben, also nur ganze Sätze oder Satzteile nehmen |
| `gap` | Pause davor |
| `shots` | Einstellungen: `at` (`start`, `end`, `@wort`, dazu Sekunden), `scene` (sonst die des Schritts), `from`, `to`, `zoom`, `panel` (`full`, `top`, `bottom`), `cut` (`slide`, `hard`, `none`), `shake` (Sekunden nach dem Schnitt) |
| `balloon` | `x`, `y`, `w` auf dem **Hochformat**, `tail` auf dem **Originalbild** (Mund). Text und Form kommen aus dem Film, können aber ersetzt werden |
| `sfx` | `clip`, `at`, `gain` |

`from` und `to` einer Einstellung sind Punkte im Originalbild. Im Hochformat ist nur rund ein Drittel der Bildbreite zu sehen, ziele deshalb genau auf Gesicht, Hand oder Gegenstand.

## Der Schluss: Hinweis auf den ganzen Film

Jeder Short endet mit einer rund sechs Sekunden langen Animation. Das letzte Bild schrumpft in ein gezeichnetes Handy, unten erscheint ein Dreieck mit der Spitze nach rechts und dahinter der Titel des Langfilms, ein Finger tippt darauf, und der Film öffnet sich. Die Erzählstimme sagt dazu: „Die komplette Geschichte ist unten verlinkt. Einfach nur auf den Titel klicken.“

Das passiert von selbst. `items` gibt den Satz als `short_end` mit aus, eine Aufnahme reicht für alle drei Shorts. Einstellen lässt es sich in `project.json`:

```json
"short_end": {"title": "Skerrow House", "scene": 24}
```

| Feld | Bedeutung |
|---|---|
| `title` | **genau der Titel, unter dem der Langfilm veröffentlicht wird**, sonst sucht der Zuschauer vergeblich. Vorgabe ist der Projekttitel |
| `scene` | Bild, das im Handy als Film zu sehen ist; eins ohne Spoiler |
| `headline`, `text`, `tap` | Überschrift (`\n` trennt Zeilen), gesprochener Satz und das Wort, bei dem der Finger tippt. Nötig für andere Sprachen als Deutsch und Englisch |

`"short_end": false` lässt den Schluss weg. Die 12 bis 18 Sekunden gelten für die Geschichte, der Schluss kommt dazu.

Sag dem Nutzer bei der Übergabe: Der Link selbst entsteht erst beim Hochladen. In YouTube Studio beim Short das Feld für das ähnliche Video („Related video“) öffnen, den Langfilm auswählen und speichern. Der Titel steht dann anklickbar unter dem Kanalnamen.

## Bildführung

- Alle zwei bis vier Sekunden ein neuer Ausschnitt. Ein Querbild gibt oft zwei oder drei her: Gesicht, Hand, das Ding im Hintergrund.
- `slide` für den ruhigen Fluss, `hard` für den Schreck.
- `top` und `bottom` zusammen setzen zwei Felder übereinander wie auf einer Comicseite. Gut, wenn zwei Dinge gleichzeitig wichtig sind. Beide gleichzeitig oder kurz nacheinander einsetzen.
- Sprechblasen zwischen `y` 0.10 und 0.72, darunter liegen die Bedienfelder von YouTube, Instagram und TikTok. Mit `tail` verschwindet die Blase beim nächsten Schnitt, damit sie nicht bei der falschen Person hängt.
- Führt ein Pfeil quer über Augen oder Nase, lieber ohne `tail`.
- **Keine Untertitel**, auch nicht in Shorts. Nur echte Sprechblasen für gesprochenen Dialog.

## Bauen

1. `python -m comic4d shorts PROJEKT --bogen` rechnet nur Kontrollbögen nach `work/sheets/short_*.jpg`. **Jeden Bogen ansehen:** abgeschnittene Gesichter, Blase über dem Mund, Papierrand, falsche Person zum Satz.
2. `python -m comic4d shorts PROJEKT` baut alle, `... shorts PROJEKT slug` nur einen. Ergebnis in `out/shorts`.
3. `build` macht die Shorts automatisch am Schluss mit.
