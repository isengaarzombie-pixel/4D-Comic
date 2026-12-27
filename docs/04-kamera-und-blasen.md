# Kamera, Sprechblasen, Schilder

Erst wenn die Bilder feststehen. Alle Positionen sind Anteile des Bildes: `[0, 0]` links oben, `[1, 1]` rechts unten.

## Kamera

- Ruhig. Ein langsames Schieben auf das zu, was die Stimme gerade meint. Zoom 1,0 bis 1,2, für Nahes bis 1,35.
- `from` und `to` sind Blickpunkte. Beginne beim Überblick und ende auf dem wichtigen Detail, oder umgekehrt, wenn das Detail die Überraschung ist.
- Zwei Szenen hintereinander nicht gleich bewegen.
- Der Flug von Bild zu Bild dauert rund zwei Sekunden, bei einem Aktwechsel etwas über drei. Noch nicht erzählte Seiten bleiben dunkel und verraten nichts.
- `shake` höchstens ein paar Mal im ganzen Film.

## Seiten

Ein Bild mit `"splash": true` füllt eine ganze Seite. Die übrigen verteilt das Werkzeug zu viert oder fünft in unterschiedlich großen Feldern. Ganzseitig nur Eröffnung, Wendepunkte und Schluss.

## Sprechblasen

- Nur für Sätze, die jemand **im Bild** sagt. Die Erzählung bekommt keine Blase, sonst wird daraus ein Untertitel.
- Mitte bei `x`, `y`, Breite `w`. `tail` ist der Punkt am Mund, auf den der Pfeil zeigt. Ohne `tail` spricht jemand außerhalb des Bildes.
- Text gleich dem Gesprochenen oder dessen Kern, ohne Regietags.
- Formen: `normal`, `shout`, `whisper`, `phone`, `creature` (zittrige Form für Unmenschliches).
- Nie über Augen, Mund, Hände oder den wichtigen Gegenstand. Abstand zum Rand lassen, die Kamera zoomt hinein.
- Sie erscheint von selbst, wenn der Satz beginnt.

## Schilder

`signs` setzt Schrift, die das Bildmodell nicht sauber kann: Klingelschild, Grabstein, Visitenkarte. Kurz halten und in Neigung und Farbe an die Fläche anpassen.

## Kontrolle

`schedule`, dann `sheet`: zeigt jede Szene so, wie die Kamera sie sieht. Jeden Bogen ansehen. Einzelne Zeitpunkte mit `still PROJEKT 12.5 80`.
