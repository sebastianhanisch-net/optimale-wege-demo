# Optimal mit Conflict-Based Search

**[→ Demo live ausprobieren](https://sebastianhanisch-optimale-wege-demo.streamlit.app/)**

Stück 4 der Reihe „Viele Fahrzeuge, eine Fläche“. Die Stücke davor (`jeder-fuer-sich-demo`, `einbahn-gaenge-demo`, `wege-reservieren-demo`) lassen
Fahrzeuge ohne Absprache, mit Einbahnen oder nacheinander mit Reservierungen fahren. Hier steht die Frage dahinter: **Was kostet die feste
Reihenfolge, und was kostet es, das Optimum zu finden?** Alle Zahlen stammen aus einem ausgedachten Modell, nicht aus einem Betrieb.

## Kernfrage

N Fahrzeuge sollen auf einer Fläche mit schmalen Gängen einmal von ihrem Start zu ihrem Ziel. Ein Takt ist ein Feld, zwei Fahrzeuge stehen nie auf
demselben Feld und tauschen nie die Plätze; wer angekommen ist, bleibt stehen (bei CBS und fester Reihenfolge; PIBT darf angekommene Fahrzeuge noch
einmal wegschieben). Gesucht ist die kleinste **Summe der Ankunftstakte**. Verglichen werden:

* **Conflict-Based Search (CBS):** jeden für sich planen, am frühesten Zusammenstoß in zwei Verbote verzweigen, immer den billigsten Fall zuerst. Optimal, solange das Knotenbudget reicht.
* **Feste Reihenfolge:** Fahrzeug 1 bis N nacheinander, jedes um die Wege der vorigen herum.
* **PIBT:** jeden Takt neu entscheiden (Regel aus dem gemeinsamen Rechenkern der Reihe, Thema von `takt-vorrang-demo`).

## Modell

* Fläche der Reihe (26 × 16 Felder, 216 befahrbar) oder eine kleine Fläche (11 × 7, 45 befahrbar) mit demselben Gangraster; Gänge ein Fahrzeug breit.
* Starts und Ziele zufällig (SplitMix64, Zufalls-Seed), alle Starts verschieden, alle Ziele verschieden, kein Ziel auf dem eigenen Start. Der Fall mit N Fahrzeugen enthält den
  mit N − 1.
* CBS verzweigt in der App höchstens 1.500 Knoten je Klick, in der vorgerechneten Messreihe höchstens 10.000. Danach gilt der Fall als nicht gelöst;
  die Summe des zuletzt entnommenen Knotens ist eine untere Schranke für das Optimum.

## Methodik

* CBS nach Sharon u. a. (2015) in der einfachen Fassung: Verbote auf Feld und Fahrt, Bestensuche nach (Summe, Zahl der Zusammenstöße, Entstehung), Einzelweg
  als A* über Feld und Takt, bei gleicher Länge der Weg mit weniger Zusammenstößen. **Nicht gebaut:** Vorrang für Kardinalkonflikte, Regeln für Gänge und
  Symmetrien, Schranken-Heuristiken, disjunktes Verzweigen. Was sie hier brächten, ist nicht gemessen; die Lösbarkeitszahlen unten gelten nur für diese
  Fassung.
* Feste Reihenfolge: ein Durchgang; im ersten Takt fährt niemand auf das Startfeld eines noch nicht geplanten Fahrzeugs. „Mit Umstellen“ rückt ein
  gescheitertes Fahrzeug an die Spitze, höchstens 30 Durchgänge.
* PIBT: höchstens 1000 Takte; gelöst, wenn alle gleichzeitig am Ziel stehen.
* Messreihe: je Fläche und je N von 2 bis 12 die 200 Instanzen mit den Zufalls-Seeds 31300 bis 31499 (4400 Fälle, `data/messung.json`, neu rechnen und
  vergleichen mit `python tools/vorrechnen.py --check`).

## Befunde (gemessen)

Alle Zahlen: Fläche der Reihe, 200 Instanzen je Fahrzeugzahl (Zufalls-Seeds 31300 bis 31499), Budget 10.000 Knoten, wenn nichts anderes dasteht.
„Über dem Optimum“ wird immer nur auf den Fällen gemessen, die CBS gelöst hat.

| Frage | Befund |
|---|---|
| Wie oft löst CBS? | Bei 2 bis 8 Fahrzeugen in mindestens 197 von 200 Fällen; bei 10 in 187, bei 12 in 164. Mit dem Budget der App (1.500) sind es bei 8 Fahrzeugen 194 und bei 12 147. |
| Wie wächst der Aufwand? | Im Mittel 1,75 verzweigte Knoten bei 4 Fahrzeugen und 2.225 bei 12 (ungelöste zählen mit 10.000); der Median geht von 0 auf 91. Bei 4 Fahrzeugen haben 149 von 200 Fällen gar keinen Zusammenstoß, bei 12 nur 5. |
| Was kostet die feste Reihenfolge bei 8 Fahrzeugen? | Im Median 3,4 % über dem Optimum. In 26 von 197 gelösten Fällen liegt sie mehr als 10 % darüber; sie scheitert in keinem; in 53 trifft sie das Optimum. |
| Scheitert die feste Reihenfolge? | Auf der Fläche der Reihe in den ersten 200 Instanzen erst ab 10 Fahrzeugen (2, 4 und 5 Instanzen bei 10, 11 und 12). Auf der kleinen Fläche bei 6 Fahrzeugen in 34 von 182 gelösten Fällen; dort liegt sie in weiteren 82 mehr als 10 % über dem Optimum. |
| Hilft Umstellen? | In allen 3.356 Fällen, die CBS gelöst hat (beide Flächen, alle N), findet das Umstellen einen Plan. Umgestellt wird nur, wenn der erste Durchgang scheitert; an den Takten der gelungenen Durchgänge ändert das nichts. Über alle 4400 Instanzen beider Flächen findet es in 81 keinen Plan; keine davon hat CBS gelöst. |
| Und PIBT? | Bei 8 Fahrzeugen im Median 15,0 % über dem Optimum (auf den gelungenen Fällen); in 19 von 197 gelösten Fällen stehen nach 1000 Takten nicht alle zugleich am Ziel. |
| Kleine Fläche | CBS löst bei 6 Fahrzeugen 182 von 200, bei 8 noch 77, bei 12 keinen. |

**Mini-Instanz von Hand:** Ein Gang aus drei Feldern mit einer Nische an der Mitte, zwei Fahrzeuge tauschen die Enden. CBS findet 7 Takte (3 und 4);
keine der zwei Reihenfolgen findet einen Plan, und PIBT stellt in 20 Zufallsfolgen zu je 200 Takten nie beide zugleich ans Ziel.

## Hypothesen (vor der Messung festgeschrieben)

| | Hypothese | Urteil |
|---|---|---|
| C1 | Bis 8 Fahrzeuge löst CBS mindestens 95 % der Fälle | **bestätigt** (mindestens 98,5 %) |
| C2 | Bei 8 liegt die feste Reihenfolge im Median weniger als 2 % über dem Optimum | **widerlegt** (3,4 %) |
| C3 | Bei 8 scheitert sie oder liegt mehr als 10 % darüber in mindestens 5 % | **bestätigt** (26 von 197, 13,2 %) |
| C4 | Das Mittel der Knoten wächst von 4 auf 12 Fahrzeuge um mehr als das Zehnfache | **bestätigt** (1,75 auf 2.225; die ungelösten sind dabei gekappt) |
| C5 | Bei 8 liegt PIBT im Median mehr als 5 % über dem Optimum | **bestätigt** (15,0 %) |
| C6 | Auf der kleinen Fläche löst CBS bei 12 weniger als die Hälfte | **bestätigt** (0 von 200) |

## Geprüft wie

* CBS gegen eine gemeinsame Zustandssuche über alle Fahrzeuge auf fünf Kleinstkarten (anderer Rechenweg, `tests/test_oracle_optimale_wege.py`), Einzelweg
  und feste Reihenfolge gegen eine Schicht-für-Schicht-Suche, jede Lösung mit der Takt-Prüfung der Reihe.
* Außerhalb der Testsuite, nicht im Test: 2.250 Kleinstfälle gegen dieselbe Zustandssuche (219 davon unlösbar, keine Abweichung) und 83 Fälle mit 4 bis 8
  Fahrzeugen gegen ein zeitexpandiertes Modell in CP-SAT (keine Abweichung).

## Ehrliche Grenzen

* Einmalige Aufgabe: keine laufenden Aufträge, keine Verspätungen, kein Drehen oder Beschleunigen.
* Starts und Ziele sind gleichverteilt zufällig; andere Verteilungen (etwa wenige Übergabeplätze) sind nicht gemessen.
* Die Prozentzahlen über dem Optimum gelten nur für die von CBS gelösten Fälle, also für die leichteren. Besonders auf der kleinen Fläche ab 8 Fahrzeugen
  ist das eine starke Auswahl.
* Die Lösbarkeitszahlen gelten für diese einfache CBS-Fassung mit diesem Budget; andere Fassungen sind nicht gemessen.
* Gemessen sind genau zwei Flächen mit einspurigen Gängen.
* Die Presets der App sind ausgesuchte Fälle; wie häufig ein Verhalten ist, steht in der Messreihe.

## Befunde und Korrekturen gegenüber dem Plan

* C2 war als „unspektakulär“ befürchtet und fiel anders aus: Der Median liegt bei 8 Fahrzeugen über der Schwelle, und im schlechtesten gelösten Fall mit
  8 Fahrzeugen braucht die feste Reihenfolge 34,0 % mehr als das Optimum.
* Zweite Fläche (klein) als Regler statt der zweiten Karte der Reihe; dort sind Zusammenstöße häufig.
* Zusätzlich: Reihenfolge mit Umstellen, zufällige Reihenfolgen je Instanz (Experiment 1), zwei eigene Hypothesen (C5, C6).
* Die App rechnet mit 1.500 statt 10.000 Knoten, damit ein Klick kurz bleibt.

## Tests

`python -m pytest tests -q`: 644 Tests (Orakel, Handfälle, Randfälle, Verdikte, Presets, Layout, App-Rauchtests, Draufsicht über Node, Prüfsummen des kopierten
Rechenkerns, Zahlen dieser README in `tests/test_claims.py`, Stichprobe der Messreihe). Laufzeit lokal unter einer Minute (Messung dieser README, nicht im
Test). Die ganze Messreihe rechnet `python tools/vorrechnen.py --check` außerhalb der Suite nach.

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Oberfläche |
| `cbs_algorithm.py` | CBS, Einzelweg, feste Reihenfolge, PIBT-Schleife, Prüfung |
| `cbs_evaluation.py` | Rechnung je Einstellung, Verdikte |
| `cbs_daten.py`, `data/messung.json`, `tools/vorrechnen.py` | vorgerechnete Messreihe und ihre Zusammenfassung |
| `cbs_szene.py` | Protokolle für die Draufsicht |
| `cbs_visualization.py`, `cbs_pdf_export.py` | Figuren, PDF |
| `cbs_constants.py`, `cbs_presets.py`, `cbs_layout.py` | Grenzen, Presets, Kopf |
| `agv_*.py`, `agv_draufsicht.html`, `ANIMATION.md` | gemeinsamer Rechenkern und Draufsicht der Reihe, unverändert kopiert |

## Bewusst nicht enthalten

Verbesserungen von CBS (siehe Methodik) und andere optimale Verfahren; andere Zielgrößen wie die Dauer bis zum letzten Fahrzeug; laufende Aufträge
(`wege-reservieren-demo`, `takt-vorrang-demo`), Verspätungen (`verzoegerte-fahrzeuge-demo`), Auftragsvergabe (`fahrzeug-auftraege-demo`).

## Literatur

* G. Sharon, R. Stern, A. Felner, N. R. Sturtevant (2015): Conflict-based search for optimal multi-agent pathfinding. Artificial Intelligence 219, S. 40–66.
* R. Stern, N. Sturtevant, A. Felner, S. Koenig u. a. (2019): Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks, [arXiv:1906.08291](https://arxiv.org/abs/1906.08291).
* K. Okumura, M. Machida, X. Défago, Y. Tamura: Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding, [arXiv:1901.11282](https://arxiv.org/abs/1901.11282).

## Lokal ausführen

```
pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly und fpdf2.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
