# Sound-Bibliothek

Geräusche, Atmosphären und Musik werden einmal erzeugt und in allen Filmen wiederverwendet. Die Bibliothek ist ein gewöhnlicher Ordner „Sound Bibliothek“ beim Nutzer, **nicht in diesem Repo**.

## 1. Finden oder anlegen

```
python -m comic4d library PROJEKT
```

Gesucht wird in dieser Reihenfolge: `"library"` in `project.json`, Umgebungsvariable `COMIC4D_LIBRARY`, dann ein Ordner „Sound Bibliothek“ neben dem Projektordner und bis zu drei Ebenen darüber. **Gibt es keine, wird neben dem Projekt eine neue, leere angelegt**, mit Kategorien, Katalog, Übersichtsseite und Anleitung.

Arbeitest du in einer Cloud-Umgebung und die Dateien des Nutzers liegen auf seinem PC, kann das Werkzeug seine Bibliothek nicht sehen. Dann zuerst in seinen verbundenen Ordnern nach „Sound Bibliothek“ mit `katalog.json` suchen und sie in deinen Arbeitsordner kopieren. Findest du nichts, frag einmal: „Hast du schon eine Sound-Bibliothek? Sonst lege ich eine an.“ Gilt „keine Rückfragen“, leg eine an und sag es. Nie eine zweite neben einer bestehenden anfangen.

## 2. Vorhandenes übernehmen

Der Befehl zeigt zu jedem offenen Klang aus `project.json` passende Sounds. Übernehmen:

```
python -m comic4d library PROJEKT take tuer=alte_tuer_knarrt_langsam bed:moor=wind_ueber_weitem_moor act1=nebelmoor_mit_cello_und_spieluhr
```

Links steht der Schlüssel im Projekt (`bed:` vor Atmosphären, `act1` … für Musik), rechts der Name in der Bibliothek.

- **Nur nehmen, was die Handlung genau trifft:** gleicher Vorgang, gleiches Material, gleicher Raum. Eine Kerkertür ist keine Wohnungstür. Die Vorschläge vergleichen nur Wörter, entscheiden musst du.
- Geräusche und Atmosphären darf jeder Film verwenden. Musik nur mit Bedacht: Zwei Filme mit demselben Hauptthema klingen gleich.
- `mix` misst den Anschlag in jeder Datei neu, übernommene Sounds sitzen also genauso auf dem Wort.

`items` lässt danach alles weg, was schon da ist. Nur der Rest wird mit ElevenLabs erzeugt.

## 3. Neues aufheben

Gib neuen Klängen in `project.json` einen verständlichen Titel in der Sprache des Nutzers:

```json
"tuer": {"prompt": "Small cellar door squeaking open, close, dry", "title": "Kellertür quietscht", "category": "Tueren", "tags": ["Tür", "Keller"]}
```

Kategorien: Tueren, Schritte, Telefon, Gegenstaende, Atem, Monster, Wasser, Fahrzeuge, Effekte. Atmosphären und Musik werden von selbst einsortiert, alles ohne Kategorie landet in „99 Unsortiert“.

Nach der Abnahme:

```
python -m comic4d library PROJEKT save
```

Doppelte werden an der Prüfsumme erkannt, nichts wird überschrieben. Am Ende muss „alles in Ordnung“ stehen. Bibliothek auf dem PC des Nutzers: die neuen Dateien samt `katalog.json` und `Uebersicht.html` dorthin zurückkopieren.

Stimmen der Figuren gehören nicht in die Bibliothek. Lade die Sounds des Nutzers nie in ein öffentliches Repo hoch.

## Für den Nutzer

`Uebersicht.html` im Bibliotheksordner öffnen: suchen, anhören, Namen kopieren. Eigene Sounds in einen Kategorie-Ordner legen und dem LLM sagen „Sound-Bibliothek aktualisieren“ (`python bibliothek.py aktualisieren` im Bibliotheksordner).
