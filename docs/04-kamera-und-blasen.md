# Kamera, Sprechblasen, Schilder

Erst wenn die Bilder feststehen. Alle Positionen sind Anteile des Bildes: `[0, 0]` links oben, `[1, 1]` rechts unten.

## Kamera

- Ruhig. Ein langsames Schieben auf das zu, was die Stimme gerade meint. Zoom 1,0 bis 1,15, für Nahes bis 1,25. Die Panels sind aus einer Seite geschnitten und werden bei mehr Zoom sichtbar weich, kleine zuerst.
- `from` und `to` sind Blickpunkte. Beginne beim Überblick und ende auf dem wichtigen Detail, oder umgekehrt, wenn das Detail die Überraschung ist.
- Zoom 1,0 zeigt das ganze Panel. **Hohe Panels abschwenken, breite entlangfahren:** `from` oben, `to` unten, Zoom bis 1,5. Ohne `camera` macht das Werkzeug das von selbst. In Szenen mit Sprechblase bleibt das ganze Panel im Bild.
- **Harter Schnitt:** `"cut": true` springt ohne Flug ins nächste Panel. Gut für Gegenschuss, Schreck und Pointe innerhalb derselben Seite. Der ruhige Flug bleibt für Ortswechsel und Übergänge. Mischen, nicht alles hart schneiden.
- Zwei Szenen hintereinander nicht gleich bewegen.
- Der Flug von Bild zu Bild dauert rund zwei Sekunden, bei einem Aktwechsel etwas über drei. Noch nicht erzählte Seiten bleiben dunkel, noch nicht erzählte Panels auf der laufenden Seite leer. So verrät nichts, was kommt.
- `shake` höchstens ein paar Mal im ganzen Film.

## Seiten

Die Aufteilung der Seiten (`pages`, siehe [02-bilder-google-flow.md](02-bilder-google-flow.md)) gilt für Prompt, Zuschnitt und Film gleichermaßen. Ändere sie nicht mehr, wenn die Seiten erzeugt sind.

`"splash": true` füllt eine ganze Seite mit einem einzigen Bild und kostet so viel wie sonst vier oder fünf Szenen. Nur verwenden, wenn der Nutzer es ausdrücklich will.

## Sprechblasen

- Nur für Sätze, die jemand **im Bild** sagt. Eine Erzählstimme bekommt keine Blase, sonst wird daraus ein Untertitel.
- Mitte bei `x`, `y`, Breite `w`, als Anteile des Panels; in hohen, schmalen Panels `w` eher 0,6 bis 0,8. `tail` ist der Punkt am Mund, auf den der Pfeil zeigt. Ohne `tail` spricht jemand außerhalb des Bildes.
- Text gleich dem Gesprochenen oder dessen Kern, ohne Regietags.
- Formen: `normal`, `shout`, `whisper`, `phone`, `creature` (zittrige Form für Unmenschliches).
- Nie über Augen, Mund, Hände oder den wichtigen Gegenstand. Abstand zum Rand lassen, die Kamera zoomt hinein.
- Sie erscheint von selbst, wenn der Satz beginnt.

## Schilder

`signs` setzt Schrift, die das Bildmodell nicht sauber kann: Klingelschild, Grabstein, Visitenkarte. Kurz halten und in Neigung und Farbe an die Fläche anpassen.

## Kontrolle

`schedule`, dann `sheet`: zeigt jede Szene so, wie die Kamera sie sieht. Jeden Bogen ansehen. Einzelne Zeitpunkte mit `still PROJEKT 12.5 80`.
