"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

import cbs_evaluation as ev


def test_instanz_cbs_abgebrochen():
    kind, text = ev.verdikt_instanz(12, None, 210, 2000, 230, None, 250, budget=2000)
    assert kind == "warning" and "**2.000 verzweigten Knoten**" in text and "**mindestens 210 Takten**" in text and "Plan mit 230 Takten" in text
    kind, text = ev.verdikt_instanz(12, None, 210, 2000, None, 3, None, budget=2000)
    assert kind == "warning" and "Auch die feste Reihenfolge findet hier keinen Plan" in text


def test_instanz_reihenfolge_ohne_plan():
    kind, text = ev.verdikt_instanz(8, 150, 150, 40, None, 4, 160)
    assert kind == "warning" and "**keinen Plan**: Fahrzeug 5 " in text and "nach 40 " in text and "**150 Takte**" in text
    assert "die vorigen (und im ersten Takt die Startfelder der noch nicht geplanten) meidet" in text


def test_instanz_gleich_gut():
    kind, text = ev.verdikt_instanz(8, 150, 150, 0, 150, None, 150)
    assert kind == "info" and "**nichts**" in text and "150 Takte (CBS: 0 verzweigte Knoten)" in text


def test_instanz_reihenfolge_teurer():
    kind, text = ev.verdikt_instanz(8, 100, 100, 1234, 103, None, 120)
    assert kind == "success" and "**3 Takte mehr**" in text and "(103 statt 100, 3,0 %)" in text and "1.234 verzweigten Knoten" in text


def test_instanz_einzahl():
    assert "(CBS: 1 verzweigter Knoten)" in ev.verdikt_instanz(8, 150, 150, 1, 150, None, 150)[1]
    assert "nach 1 verzweigtem Knoten die kleinste Summe" in ev.verdikt_instanz(8, 150, 150, 1, None, 4, 160)[1]
    text = ev.verdikt_instanz(8, 100, 100, 1, 101, None, 120)[1]
    assert "**1 Takt mehr**" in text and "nach 1 verzweigtem Knoten." in text


def test_ordnungen_alle_scheitern():
    kind, text = ev.verdikt_ordnungen([None] * 5, 100)
    assert kind == "warning" and "Von 5 " in text and "**keine**" in text


def test_ordnungen_ohne_optimum():
    kind, text = ev.verdikt_ordnungen([110, 120, None], None)
    assert kind == "info" and "Von 3 zufälligen Reihenfolgen scheitern 1." in text and "zwischen 110 und 120 " in text and "bleibt offen" in text


def test_ordnungen_keine_trifft():
    kind, text = ev.verdikt_ordnungen([101, 102, None, None], 100)
    assert kind == "warning" and "scheitern 2, **0 erreichen das Optimum** von 100 Takten" in text


def test_ordnungen_schwelle_haelfte():
    assert ev.verdikt_ordnungen([100, 100, 101, 102], 100)[0] == "info"          # genau die Hälfte
    assert ev.verdikt_ordnungen([100, 101, 101, 102], 100)[0] == "success"


def _suche(anteil, median=3, ungeloest=0):
    return {"n": 9, "geloest": int(2 * anteil), "geloest_live": 111, "faelle": 200, "anteil_geloest": anteil, "knoten_median": median, "knoten_mittel": 812.4,
            "ohne_konflikt": 17}


def test_suche_schwellen_und_zahlen():
    kind, text = ev.verdikt_suche(_suche(95.0), budget=10000)
    assert kind == "success"
    assert "Mit 9 Fahrzeugen löst CBS **190 von 200** Fällen innerhalb von 10.000" in text and "Median liegt bei 3 Knoten" in text
    assert "Mittel bei 812 " in text and "17 Fälle haben gar keinen" in text and "Knotenbudget der App (1.500) wären es 111." in text
    assert ev.verdikt_suche(_suche(94.5))[0] == "info"
    assert ev.verdikt_suche(_suche(50.0))[0] == "info"
    assert ev.verdikt_suche(_suche(49.5))[0] == "warning"
    assert "bei 2,5 Knoten" in ev.verdikt_suche(_suche(99.0, median=2.5))[1]


def _preis(schlecht=12, scheitert=4, faelle=180):
    r = {"faelle": faelle, "scheitert": scheitert, "schlecht": schlecht, "median": 1.25, "anteil_schlecht": 100.0 * schlecht / faelle if faelle else None}
    return {"n": 8, "reihenfolge": r, "pibt": {"median": 7.0}}


def test_preis_zahlen_und_schwelle():
    kind, text = ev.verdikt_preis(_preis())
    assert kind == "success" and "180 Fällen" in text and "mit 8 Fahrzeugen" in text and "Reihenfolge in 4, und in 8 weiteren" in text
    assert "mehr als 10 % über" in text and "1,2 % darüber, PIBT 7,0 %." in text
    assert ev.verdikt_preis(_preis(schlecht=9))[0] == "success"                 # genau 5 %
    assert ev.verdikt_preis(_preis(schlecht=8))[0] == "info"


def test_preis_ohne_geloeste_faelle():
    kind, text = ev.verdikt_preis(_preis(schlecht=0, scheitert=0, faelle=0))
    assert kind == "warning" and "keinen Fall gelöst" in text


def test_formate():
    assert ev.zahl(2.345, 2) in ("2,35", "2,34") and ev.zahl(2.0) == "2,0"
    assert ev.tausend(10000) == "10.000" and ev.takte(None) == "kein Plan" and ev.takte(7) == "7 Takte" and ev.anteil(3, 4) == "3 von 4"
