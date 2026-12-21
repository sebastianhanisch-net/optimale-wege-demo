# ANIMATION.md: Draufsicht der AGV-Linie (Szenenformat 1)

Gemeinsam für alle Demos der Linie, unverändert kopiert. Drei Dateien ohne Bibliothek und ohne Netzzugriff: `agv_szene.py` (Protokoll zu Szene und Seite),
`agv_draufsicht.html` (Blöcke `daten`, `kern` ohne DOM, `ui`), `tests/draufsicht_pruefen.js` (Prüfung mit Node). Die Szene rechnet nichts neu.

## Bild

* Gänge hell, Regalblöcke als Flächen, Einbahnrichtungen als Winkelpfeile.
* Zustand über Form **und** Farbe: gefüllter Kreis = fährt, Ring = wartet 1 bis 9 Takte, Quadrat = steht seit 10 Takten oder länger, Raute = ohne Auftrag.
* Marken: `kreis` (Rahmen je Fahrzeug, gestrichelter Kasten um den Kreis mit Aufschrift „Wartekreis“), `dahinter` (gestrichelter Kreis), `troedelt` (Dreieck),
  `erbt` (zweiter Ring), `hervor` (dicker Ring).
* Wege als Linien (`wege`), Vorrangnummer im Fahrzeug (ab 13 px Feldgröße, sonst nur beim gewählten), Ziel und reservierte Felder (mit „Takte voraus“) beim
  angetippten oder ausgewählten Fahrzeug.
* Ein oder zwei Felder mit gemeinsamem Zeitregler (ab 900 px nebeneinander, darunter untereinander), drei Tempi (2, 5, 14 Takte je Sekunde), gleitende Bewegung
  (entfällt bei reduzierter Bewegung), hell und dunkel.

## Szene

Zustand t = Positionen nach t Takten des Laufs; gezeigt werden die Zustände `von` bis `bis` einschließlich. Alle Werte ganzzahlig.

| Feld | Inhalt | Pflicht |
|---|---|---|
| `format` | 1 | ja |
| `karte` | `b`, `h`, `frei` (Liste [x, y] in Feldnummern-Reihenfolge), `einbahn` (Liste [von, nach] der nur so befahrbaren Kanten) | ja |
| `n`, `von`, `bis` | Fahrzeuge und Ausschnitt | ja |
| `pos` | je Zustand die Feldnummer je Fahrzeug | ja |
| `steht` | je Zustand: Takte ohne Bewegung (ab Takt 0 gezählt, auch vor `von`) | ja |
| `untertitel` | Zeile unter der Überschrift | ja (auch leer) |
| `ziel` | je Zustand das Zielfeld, -1 = ohne Auftrag | nein |
| `fertig` | je Zustand die seit `von` erreichten Ziele | nein |
| `marken` | je Zustand [[Fahrzeug, Art]] | nein |
| `vorrang` | je Zustand die Vorrangnummer je Fahrzeug | nein |
| `plaene` | [Takt, Wege oder null]: Reservierungen; Weg[k] = Feld zum Zeitpunkt Takt + k; die letzte Planung mit Takt ≤ t gilt | nein |
| `wege` | feste Wege je Fahrzeug (Feldnummern) | nein |
| `zaehler` | [[Beschriftung, Wert je Zustand]] | nein |
| `hervor` | anfangs gewähltes Fahrzeug (0 …) | nein |

Seite: `{"dunkel": bool, "felder": [{"titel": str, "szene": Szene}, ...]}` im Block `daten`; `<` steht als Escape. Höhe meldet die Seite selbst mit
`streamlit:iframe:setSize`; in der App `st.iframe(html, height="content")` (Streamlit 1.64 oder neuer).

## Skriptprüfung

`node draufsicht_pruefen.js seite.html`: je Szene und Takt Zustände, Orte, Marken und Zähler gegen eine unabhängige Zählung, keine zwei Fahrzeuge auf einem Feld,
kein Sprung, Reservierung gleich nächster Fahrt, Zeichnen gegen einen Ersatzkontext (drei Breiten, hell und dunkel), Bedienung gegen ein nachgebautes `document`.
Letzte Zeile: `GESAMT: <n> Prüfungen, <m> Fehler`.

## Nicht geprüft

Echter Browser (das macht die Hauptsitzung), Lesbarkeit bei sehr vielen Fahrzeugen auf dem Telefon, Farbwahrnehmung.
