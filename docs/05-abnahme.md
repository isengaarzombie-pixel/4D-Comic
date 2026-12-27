# Abnahme

`build` endet mit der technischen Prüfung: Format, Länge, Lautheit (rund −14 LUFS), Spitzen, schwarze Stellen, keine Untertitel. Das reicht nicht. Danach selbst ansehen:

1. Alle Kontrollbögen in `work/sheets`.
2. Je Minute zwei, drei Standbilder aus dem **fertigen** Video, dazu Anfang, jeder Aktwechsel und Schluss.
3. Mitten in einem Kameraflug: Verrät eine Nachbarseite, was noch kommt?
4. Die Comicseiten: Ist auf jedem Feld das Wichtige noch zu sehen, oder wurde es weggeschnitten?
5. Ton stichprobenartig mit `creative_transcribe_audio` abschreiben lassen und mit dem Skript vergleichen: verschluckte Wörter, vorgelesene Regietags, falsche Namen.

Was du nicht prüfen kannst, sagst du dem Nutzer: Betonung, Wirkung der Musik und Lautstärke der Geräusche muss ein Mensch anhören.

## Bekannte Stolperstellen

| Problem | Ursache und Lösung |
|---|---|
| Untertitel oder .srt im Ergebnis | Nie erzeugen. Der Nutzer hat keine bestellt. |
| Eine Szene beginnt mit dem Ende des vorigen Satzes | Absatzgrenze falsch, `take_cuts` setzen |
| Knarzen bei lauten Stellen | Der AAC-Encoder überschwingt. Das Werkzeug misst deshalb an der fertigen Datei und regelt nach. Nicht selbst mit ffmpeg neu mischen. |
| Zwei Figuren werden verwechselt | Haarfarbe, Umriss und Leitfarbe schon im Besetzungsblatt trennen |
| Bildfehler erst im fertigen Film entdeckt | Bilder wurden nur klein angesehen. Einzelprüfung nachholen. |
| Handlung unverständlich | Mehr Zusammenhang in die Erzählung, nicht mehr Bilder |
| Flow meldet Nutzungslimit | Warten, meist bis zum nächsten Tag. Ton und Schnitt vorziehen. |
| Render bricht nach Zeitgrenze ab | `python -m comic4d part PROJEKT VON BIS DATEI` rechnet Teilstücke, oder im Hintergrund laufen lassen |
