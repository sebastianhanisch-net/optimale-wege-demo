"""Jede Zahl der README mit ihrer Bedingung. Die Messreihe liegt in data/messung.json (test_daten.py rechnet eine Stichprobe nach,
tools/vorrechnen.py --check die ganze Reihe). Nicht hier geprüft: die Abgleiche „außerhalb der Testsuite“, die die README so nennt."""

from pathlib import Path

import pytest

import cbs_algorithm as A
import cbs_constants as C
import cbs_daten as D
from agv_karte import karte_aus_bild

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
L = {z["n"]: z for z in D.reihe("linie")}
K = {z["n"]: z for z in D.reihe("klein")}
ALLE = [z for k in C.KARTEN_NAMEN for n in C.N_MESSUNG for z in D.faelle(k, n)]


def test_modellangaben():
    assert (C.karte("linie").b, C.karte("linie").h, C.karte("linie").m) == (26, 16, 216)
    assert (C.karte("klein").b, C.karte("klein").h, C.karte("klein").m) == (11, 7, 45)
    assert C.BUDGET_LIVE == 1500 and C.BUDGET_MESSUNG == 10000 and C.UMSTELL_VERSUCHE == 30 and A.PIBT_TAKTE == 1000
    assert C.N_MESSUNG == tuple(range(2, 13)) and C.MESS_SEEDS == tuple(range(31300, 31500)) and len(ALLE) == 4400


def test_wie_oft_loest_cbs():
    assert min(L[n]["geloest"] for n in range(2, 9)) == 197
    assert (L[10]["geloest"], L[12]["geloest"]) == (187, 164)
    assert (L[8]["geloest_live"], L[12]["geloest_live"]) == (194, 147)


def test_aufwand():
    assert L[4]["knoten_mittel"] == pytest.approx(1.75) and round(L[12]["knoten_mittel"]) == 2225
    assert (L[4]["knoten_median"], L[12]["knoten_median"]) == (0, 91)
    assert (L[4]["ohne_konflikt"], L[12]["ohne_konflikt"]) == (149, 5)


def test_feste_reihenfolge_bei_acht():
    r = L[8]["reihenfolge"]
    assert r["faelle"] == 197 and r["scheitert"] == 0 and r["schlecht"] == 26 and r["optimal"] == 53
    assert round(r["median"], 1) == 3.4 and round(r["anteil_schlecht"], 1) == 13.2 and round(r["max"], 1) == 34.0


def test_wann_die_reihenfolge_scheitert():
    """In allen 200 Instanzen gezählt, auch in den von CBS nicht gelösten."""
    je_n = [sum(1 for z in D.faelle("linie", n) if z["reihenfolge"] < 0) for n in C.N_MESSUNG]
    assert je_n == [0] * 8 + [2, 4, 5]
    r = K[6]["reihenfolge"]
    assert r["faelle"] == 182 and r["scheitert"] == 34 and r["schlecht"] - r["scheitert"] == 82


def test_umstellen_findet_in_allen_geloesten_faellen_einen_plan():
    geloest = [z for z in ALLE if z["cbs"] >= 0]
    assert len(geloest) == 3356
    assert all(z["umstellen"] >= 0 for z in geloest)
    assert all(z["umstellen"] == z["reihenfolge"] for z in geloest if z["reihenfolge"] >= 0)


def test_umstellen_ueber_alle_instanzen():
    ohne = [z for z in ALLE if z["umstellen"] < 0]
    assert len(ohne) == 81 and all(z["cbs"] < 0 for z in ohne)


def test_pibt_bei_acht():
    p = L[8]["pibt"]
    assert p["scheitert"] == 19 and p["faelle"] == 197 and round(p["median"], 1) == 15.0


def test_kleine_flaeche():
    assert (K[6]["geloest"], K[8]["geloest"], K[12]["geloest"]) == (182, 77, 0)


def test_hypothesen():
    assert min(L[n]["anteil_geloest"] for n in range(2, 9)) == pytest.approx(98.5)      # C1
    assert L[8]["reihenfolge"]["median"] > 2                                              # C2 widerlegt
    assert L[8]["reihenfolge"]["anteil_schlecht"] >= 5                                    # C3
    assert L[12]["knoten_mittel"] > 10 * L[4]["knoten_mittel"]                            # C4
    assert L[8]["pibt"]["median"] > 5                                                     # C5
    assert K[12]["geloest"] < 100                                                         # C6


def test_mini_instanz():
    karte = karte_aus_bild(["...", "#.#"])
    links, rechts = karte.zelle(0, 0), karte.zelle(2, 0)
    starts, ziele = [links, rechts], [rechts, links]
    erg = A.cbs(karte, starts, ziele)
    assert erg.kosten == 7 and sorted(len(w) - 1 for w in erg.wege) == [3, 4]
    assert not any(A.reihenfolge(karte, starts, ziele, o).geloest for o in ([0, 1], [1, 0]))
    assert not any(A.pibt_einmal(karte, starts, ziele, seed, max_takte=200).geloest for seed in range(20))


@pytest.mark.parametrize("text", [
    "höchstens 1.500 Knoten je Klick", "höchstens 10.000", "31300 bis 31499", "4400 Fälle", "mindestens 197 von 200", "bei 10 in 187, bei 12 in 164",
    "194 und bei 12 147", "1,75 verzweigte Knoten", "2.225 bei 12", "von 0 auf 91", "149 von 200", "bei 12 nur 5", "3,4 % über dem Optimum",
    "26 von 197", "in 53 trifft sie", "(2, 4 und 5 Instanzen bei 10, 11 und 12)", "34 von 182", "weiteren 82", "3.356 Fällen", "15,0 % über dem Optimum",
    "19 von 197", "182 von 200, bei 8 noch 77, bei 12 keinen", "CBS findet 7 Takte (3 und 4)", "mindestens 98,5 %", "13,2 %", "0 von 200", "34,0 % mehr", "4400 Instanzen beider Flächen findet es in 81 keinen Plan",
])
def test_die_zahl_steht_auch_in_der_readme(text):
    assert text in " ".join(README.split())
