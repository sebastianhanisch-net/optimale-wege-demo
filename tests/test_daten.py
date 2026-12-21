"""Die vorgerechnete Messreihe: Form, innere Widerspruchsfreiheit und eine Stichprobe, die exakt nachgerechnet wird.
Die ganze Reihe rechnet `python tools/vorrechnen.py --check` nach (außerhalb der Suite, etwa 20 Minuten mit 3 Prozessen)."""

import sys
from pathlib import Path

import pytest

import cbs_constants as C
import cbs_daten as D

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import vorrechnen as V  # noqa: E402


@pytest.mark.parametrize("karte", list(C.KARTEN_NAMEN))
@pytest.mark.parametrize("n", C.N_MESSUNG)
def test_jede_zeile_ist_in_sich_stimmig(karte, n):
    zeilen = D.faelle(karte, n)
    assert [z["seed"] for z in zeilen] == list(C.MESS_SEEDS)
    for z in zeilen:
        assert 0 < z["schranke_wege"] <= z["schranke"]
        assert 0 <= z["verzweigt"] <= C.BUDGET_MESSUNG
        if z["cbs"] >= 0:
            assert z["cbs"] == z["schranke"]
            for verfahren in ("reihenfolge", "umstellen", "pibt"):
                assert z[verfahren] == -1 or z[verfahren] >= z["cbs"]          # nichts schlägt das Optimum
        else:
            assert z["verzweigt"] == C.BUDGET_MESSUNG
        if z["reihenfolge"] >= 0:
            assert z["umstellen"] == z["reihenfolge"]                          # ohne Scheitern wird nichts umgestellt


def test_budget_in_der_datei():
    assert D.laden()["budget"] == C.BUDGET_MESSUNG and D.laden()["spalten"] == list(D.SPALTEN)


def test_kleine_faelle_sind_ein_anfangsstueck_der_grossen():
    """Mehr Fahrzeuge heißt: dieselben und weitere. Die Summe der kürzesten Wege kann also nur wachsen."""
    for karte in C.KARTEN_NAMEN:
        for n in C.N_MESSUNG[1:]:
            assert all(a["schranke_wege"] < b["schranke_wege"] for a, b in zip(D.faelle(karte, n - 1), D.faelle(karte, n)))


STICHPROBE = [("linie", 2, 31300), ("linie", 5, 31377), ("linie", 8, 31301), ("linie", 8, 31450), ("linie", 10, 31412), ("klein", 3, 31333),
              ("klein", 5, 31499), ("klein", 6, 31304)]


@pytest.mark.parametrize("karte,n,seed", STICHPROBE)
def test_stichprobe_wird_exakt_nachgerechnet(karte, n, seed):
    gespeichert = D.faelle(karte, n)[seed - C.MESS_SEEDS[0]]
    assert V.zeile((karte, n, seed)) == [gespeichert[s] for s in D.SPALTEN]


def test_quantil_und_zusammenfassung_von_hand():
    assert D.quantil([3, 1, 2, 4], 0.5) == 2 and D.quantil([3, 1, 2, 4], 0.9) == 4 and D.quantil(list(range(1, 11)), 0.9) == 9
    zeilen = [{"cbs": 100, "reihenfolge": 100, "umstellen": 100, "pibt": 120}, {"cbs": 100, "reihenfolge": 111, "umstellen": 111, "pibt": -1},
              {"cbs": 100, "reihenfolge": -1, "umstellen": 105, "pibt": 110}, {"cbs": -1, "reihenfolge": 90, "umstellen": 90, "pibt": 90}]
    r = D.verfahren_zeile(zeilen, "reihenfolge")
    assert (r["faelle"], r["scheitert"], r["optimal"], r["schlecht"]) == (3, 1, 1, 2)
    assert r["median"] == pytest.approx(5.5) and r["max"] == pytest.approx(11.0) and r["anteil_schlecht"] == pytest.approx(200 / 3)
    u = D.verfahren_zeile(zeilen, "umstellen")
    assert u["scheitert"] == 0 and u["schlecht"] == 1 and u["median"] == pytest.approx(5.0)
    p = D.verfahren_zeile(zeilen, "pibt")
    assert p["scheitert"] == 1 and p["median"] == pytest.approx(15.0) and p["schlecht"] == 2   # genau 10 % zählt nicht als schlecht
