# Sound-Bibliothek

Alle Geräusche, Atmosphären und Musikstücke aus unseren Produktionen, sortiert und wiederverwendbar.

**Anhören und suchen:** `Uebersicht.html` doppelklicken. Mit einem Klick auf den Namen rechts wird er kopiert.

**Eigene Sounds dazulegen:** Datei in den passenden Kategorie-Ordner kopieren und Claude sagen „Sound-Bibliothek aktualisieren“.

Der Ordner darf verschoben werden, solange alles darin zusammenbleibt.

## Für das LLM: Ablauf bei jeder neuen Produktion

Mit dem Repo 4D-Comic geht das über `python -m comic4d library PROJEKT`. Ohne das Repo so:

1. **Zuerst hier suchen, dann erst erzeugen.** Für jedes Geräusch der Tonliste: `python bibliothek.py suche tür knarrt` (deutsch oder englisch, durchsucht auch die Prompts).
2. Passt ein Sound genau zur Handlung, kopieren: `python bibliothek.py hole "PROJEKT/sfx" tuer_knarrt_kurz=door`. Links steht der Name hier, rechts der Name im Projekt. Atmosphären nach `beds`, Musik nach `music`.
3. Nur was fehlt oder nicht genau passt, neu mit ElevenLabs erzeugen. Kein halb passendes Geräusch nehmen, nur weil es schon da ist.
4. Nach der Produktion jeden neuen Sound aufnehmen:
   `python bibliothek.py neu datei.mp3 "Tueren" "Kellertür quietscht" --tags "Tür, Keller" --prompt "der englische Prompt" --projekt "Filmtitel"`
5. `python bibliothek.py pruefen` muss „alles in Ordnung“ melden.

- `katalog.json` enthält zu jedem Sound Dauer, Lautheit und Zeitpunkte. `treffer` ist die lauteste Stelle: So lange vor dem Bildmoment muss der Sound starten.
- Dieselbe Musik nicht in mehreren Filmen als Hauptthema verwenden, sonst klingen sie gleich. Geräusche und Atmosphären sind unbedenklich.
- Unter `12 Sprecher` gehören nur Sätze, die in jedem Film gleich sind, etwa der Schlusssatz der Shorts. Andere Sprachaufnahmen gehören nicht hierher.
- Nichts überschreiben oder löschen, außer der Nutzer verlangt es.
