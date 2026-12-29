# Stimmen, Geräusche und Musik über den ElevenLabs-MCP

Nur der Connector, keine API-Schlüssel. Werkzeugnamen und Felder können sich ändern: im Zweifel zuerst die Beschreibung des Werkzeugs lesen (`creative_get_guide`, `creative_get_model_schema`). Alles verbraucht Guthaben des Nutzers. Nenne vor dem Start die Zeichenzahl aus `items` und frage, wenn sein Guthaben knapp ist (`account_get_usage`).

## Stimmen besetzen

- Eigene Stimme des Nutzers, falls er eine nennt; sonst mit `creative_list_voices` suchen. Voice-IDs nie erfinden.
- Jede sprechende Figur bekommt eine andere Stimme. Alter, Geschlecht und Akzent passend zum Bild, und die Stimme muss die Sprache des Films gut können.
- Modell **Eleven v3** (`eleven_v3`), `language_code` setzen.
- Die ID in `project.json` unter `voices` eintragen.

## Erzeugen

`python -m comic4d items PROJEKT` schreibt `work/items.json`: je Stimme fertige Listen mit höchstens 18 Einträgen, dazu Geräusche und Musik.

1. `creative_create_flow` mit dem Filmtitel.
2. Je Liste ein `creative_add_flow_list_node` (Text). Mehr als 18 Einträge vermeiden, sonst fehlen später Wortzeiten.
3. `creative_add_flow_node` für Sprache mit Stimme und Modell, über `connect_from` an die Liste gehängt.
4. `creative_run_flow_nodes`, **eine** Fassung je Eintrag, rund 100 Sekunden warten.
5. `creative_get_flow_run_status`, Antwort in eine Datei speichern lassen (`_save_result_to_file`, falls vorhanden).
6. `python -m comic4d fetch PROJEKT antwort1.json antwort2.json`. Das Werkzeug erkennt jede Aufnahme am Text, lädt sie und merkt sich die Wortzeiten. Unter „noch offen“ steht, was fehlt.

Geräusche und Musik genauso mit den passenden Modellen. Nie denselben Auftrag blind wiederholen, er wird neu berechnet.

## Aufnahmen prüfen, bevor geschnitten wird

Zwei Fehler von Eleven v3 kommen oft vor und fallen sonst erst im fertigen Film auf.

**Abgeschnittene Satzenden.** Die letzte Silbe fehlt oder bricht hart ab. Prüfe das Ende jeder Aufnahme: Steht das letzte Wort vollständig in der Abschrift, und klingt der Ton aus, statt abzureißen? Wenn nicht:
1. Den Text mit dem Anhang ` [long pause] Hm.` neu erzeugen. Dann trifft der Abbruch das „Hm.“ und nicht den Satz.
2. Nach `fetch` das „Hm.“ in der Pause davor aus `audio/raw` wegschneiden, dabei den Ausklang stehen lassen.
3. Den Anhang auch aus `project.json` und das Wort aus `work/words.json` entfernen, sonst stimmt die Wortzahl nicht.

**Falsche Wortzeiten.** Die mitgelieferten Zeiten können um Sekunden danebenliegen, auch wenn `cut` „wortgenau“ meldet: Das heißt nur, dass die Zahl der Wörter stimmt. Lass deshalb die fertigen Dateien mit `creative_transcribe_audio` abschreiben, und zwar vor `cut`:
1. Die Audiodatei als eigene Datei anhängen (`creative_attach_reference_file`). Eine Abschrift direkt am Sprachknoten kann einfach den Prompt zurückgeben und beweist dann nichts.
2. Abschrift mit dem Skript vergleichen: fehlende, doppelte oder dazuerfundene Wörter, vorgelesene Regietags.
3. Weichen Zeiten ab, die `words` der Abschrift (`text`, `start`, `end`, `type`) unter dem Namen der Aufnahme in `work/words.json` eintragen. Ein späteres `fetch` überschreibt sie wieder.

Die Abschrift kostet Guthaben. Nenne es zusammen mit den Aufnahmen.

## Schneiden

`cut` schneidet die Aufnahmen auf Szenen und kürzt zu lange Pausen. Steht bei einer Aufnahme „GESCHAETZT, bitte pruefen“, fehlten Wortzeiten: Aufnahme mit `creative_transcribe_audio` abschreiben lassen und die Absatzgrenzen in Sekunden unter `take_cuts` eintragen, z. B. `"take_cuts": {"take_02": [13.4, 25.1, 39.8]}`. Kontrolle: 12 bis 17 Zeichen je Sekunde sind normal, starke Ausreißer sind fast immer ein falscher Schnitt.

## Geräusche

Erst in der [Sound-Bibliothek](09-sound-bibliothek.md) suchen, nur Fehlendes erzeugen.

Weniger, dafür genau. Ein Geräusch sitzt auf dem **Wort**, das es auslöst, oder auf dem Moment, in dem das Bild ankommt.

- Prompt: ein Vorgang, Material, Entfernung, „dry, no music, no voices“. „Three slow knocks on an old oak door, close, dry“ statt „scary door sound“.
- `"at": "L0@klopfte"` setzt den Anschlag auf das Wort. Das Werkzeug sucht den lautesten Punkt der Datei und schneidet Leerlauf weg.
- Je Szene null bis zwei Geräusche plus eine leise Atmosphäre (`beds`), die zum Ort gehört und nahtlos weiterläuft, solange der Ort gleich bleibt.
- Pegel relativ zur Stimme: Ein Geräusch darf erschrecken, aber keinen Satz verdecken. Schreckmomente gehören ans Satzende.
- Stille ist ein Geräusch. Vor dem größten Schreck Musik mit `music_mute` wegnehmen.

## Musik

Ein Stück je Akt, 2 bis 3 Minuten, instrumental, ohne Gesang, mit klarer Entwicklung. Im Prompt Instrumente und Tempo nennen, keine Künstlernamen. Neuer Akt: `"act": true` an der Szene. Die Musik geht unter der Stimme von selbst zurück und in Pausen wieder hoch.
