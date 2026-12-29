# Kamera, Sprechblasen, Schilder

Erst wenn die Bilder feststehen. Alle Positionen sind Anteile des Bildes: `[0, 0]` links oben, `[1, 1]` rechts unten.

## Kamera

- Ruhig. Ein langsames Schieben auf das zu, was die Stimme gerade meint. Zoom 1,0 bis 1,15, für Nahes bis 1,25. Die Panels sind aus einer Seite geschnitten und werden bei mehr Zoom sichtbar weich, in der Dreierreihe zuerst.
- `from` und `to` sind Blickpunkte. Beginne beim Überblick und ende auf dem wichtigen Detail, oder umgekehrt, wenn das Detail die Überraschung ist.
- Zwei Szenen hintereinander nicht gleich bewegen.
- Der Flug von Bild zu Bild dauert rund zwei Sekunden, bei einem Aktwechsel etwas über drei. Noch nicht erzählte Seiten bleiben dunkel und verraten nichts.
- `shake` höchstens ein paar Mal im ganzen Film.

## Seiten

Das Werkzeug verteilt die Szenen zu viert oder fünft auf Seiten; dieselbe Aufteilung steht in den Seitenprompts. Mit `pages` lässt sie sich von Hand festlegen, zum Beispiel damit eine Pointe erst auf der nächsten Seite kommt. Ändere sie nicht mehr, wenn die Seiten erzeugt sind.

`"splash": true` füllt eine ganze Seite mit einem einzigen Bild und kostet so viel wie sonst vier oder fünf Szenen. Nur verwenden, wenn der Nutzer es ausdrücklich will.

## Sprechblasen

- Nur für Sätze, die jemand **im Bild** sagt. Eine Erzählstimme bekommt keine Blase, sonst wird daraus ein Untertitel.
- Mitte bei `x`, `y`, Breite `w`. `tail` ist der Punkt am Mund, auf den der Pfeil zeigt. Ohne `tail` spricht jemand außerhalb des Bildes.
- Text gleich dem Gesprochenen oder dessen Kern, ohne Regietags.
- Formen: `normal`, `shout`, `whisper`, `phone`, `creature` (zittrige Form für Unmenschliches).
- Nie über Augen, Mund, Hände oder den wichtigen Gegenstand. Abstand zum Rand lassen, die Kamera zoomt hinein.
- Sie erscheint von selbst, wenn der Satz beginnt.

## Schilder

`signs` setzt Schrift, die das Bildmodell nicht sauber kann: Klingelschild, Grabstein, Visitenkarte. Kurz halten und in Neigung und Farbe an die Fläche anpassen.

## Kontrolle

`schedule`, dann `sheet`: zeigt jede Szene so, wie die Kamera sie sieht. Jeden Bogen ansehen. Einzelne Zeitpunkte mit `still PROJEKT 12.5 80`.
