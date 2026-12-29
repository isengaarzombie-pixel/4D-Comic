# project.json

Eine fertige Vorlage legt `init` an. Positionen sind Anteile von 0 bis 1, Pegel in dB, Zeiten in Sekunden.

## Oben

| Feld | Bedeutung |
|---|---|
| `title`, `slug`, `end_text` | Titel im Film, Dateiname, Schlusswort |
| `language` | Sprachcode für ElevenLabs |
| `narrator` | Kürzel der Erzählstimme; sie spricht auch den Schlusssatz der Shorts, selbst wenn der Film keinen Erzähler hat |
| `style` | Stilbeschreibung, steht in jedem Seitenprompt |
| `cast` | `name` (GROSS), `role`, `look`, `keep` (Satz, der angehängt wird, sobald die Figur in der Szene vorkommt) |
| `voices` | Kürzel → `name`, `voice_id` |
| `library` | Pfad zur Sound-Bibliothek, nur nötig, wenn sie nicht neben oder über dem Projektordner liegt |
| `beds` | Atmosphären → `prompt`, `level` (um −36), `seconds`; für die Bibliothek `title`, `tags` |
| `sfx` | Geräusche → `prompt`, `seconds`, `boost`, `deep` (tiefe Schläge), `reverb`; für die Bibliothek `title`, `category`, `tags` |
| `music` | je Akt `prompt`, `seconds` |
| `scenes` | siehe unten |
| `cover` | Startbild und Vorspann, siehe [08-startbild.md](08-startbild.md) |
| `shorts` | drei Hochkant-Shorts, siehe [07-shorts.md](07-shorts.md) |
| `short_end` | Hinweis auf den ganzen Film am Schluss jedes Shorts, siehe ebenda |
| wahlweise | `pages` (Seiten von Hand: Liste aus `{"scenes": [...], "layout": ..., "boxes": ...}`, siehe [02-bilder-google-flow.md](02-bilder-google-flow.md); nur Szenennummern gehen auch, z. B. `[1,2,3,4]`), `take_cuts`, `pace` (`max_pause`, `take_chars`), `music_gain`, `title_color`, `crf` |

## Szene

| Feld | Bedeutung |
|---|---|
| `id` | Nummer, das Panel heißt `images/01.jpg` (schneidet `panels` aus `pages/`) |
| `prompt` | Beschreibung des Panels ohne Stil, beginnt mit Einstellung und Kamerawinkel |
| `cut` | harter Schnitt in diese Szene statt Kameraflug |
| `splash` | ganze Seite, kostet ein eigenes Bild; nur auf ausdrücklichen Wunsch |
| `act` | neuer Akt: Seitenwechsel mit Atempause und nächstem Musikstück |
| `tone` | Regietag der Erzählung ab hier, beginnt eine neue Aufnahme |
| `lines` | `who`, `text`, wahlweise `gap` (Pause davor), `gain`, `effect` (`phone`, `wall`, `room`, `creature`, `scream`), `balloon` |
| `balloon` | `text`, `x`, `y`, `w`, `tail`, `style` |
| `camera` | `from`, `to`, `zoom` |
| `bed` | Atmosphäre |
| `sfx` | Liste aus `clip`, `at`, `gain`, wahlweise `cut` und `hit` (Ausschnitt und Anschlag in der Datei) |
| `signs` | Schrift im Bild: `text`, `x`, `y`, `h`, `rot`, `color` |
| `shake` | `at`, `amount` |
| `music_mute` | Liste aus `from`, `to` |
| `voice_delay`, `tail`, `glide`, `max_pause` | Tempo dieser Szene |
| `trim` | Rand des Bildes wegschneiden: links, oben, rechts, unten |
| `no_keep` | `keep`-Sätze hier weglassen |

## Anker

`arrive` (Kamera ist da), `start`, `end` der Szene, `L0.start`, `L0.end` (Zeile, ab 0 gezählt), `L0@wort` (Wortbeginn). Dazu Sekunden: `L1@tuer-0.2`.
