"""Randfälle: n = 1, n = 2, die Reglergrenzen und entartete Eingaben."""

import pytest

import cbs_algorithm as A
import cbs_constants as C
import cbs_evaluation as ev


def test_ein_fahrzeug_nimmt_seinen_kuerzesten_weg():
    karte = C.karte("linie")
    starts, ziele = A.instanz(karte, 1, 5)
    for erg in (A.cbs(karte, starts, ziele), A.reihenfolge(karte, starts, ziele), A.pibt_einmal(karte, starts, ziele, 5)):
        assert erg.geloest and erg.kosten == A.untere_schranke(karte, starts, ziele)


def test_ziel_gleich_start_kostet_nichts():
    karte = C.karte("klein")
    erg = A.cbs(karte, [3], [3])
    assert erg.geloest and erg.kosten == 0 and erg.wege == [[3]]
    assert A.pibt_einmal(karte, [3], [3], 1).kosten == 0


@pytest.mark.parametrize("karte", list(C.KARTEN_NAMEN))
@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
def test_reglergrenzen_laufen_durch(karte, n):
    a = ev.analysiere(n, karte, C.DEFAULT_SEED)
    k = C.karte(karte)
    assert a.cbs.schranke >= a.schranke_wege
    for erg in (a.cbs, a.reihenfolge, a.umstellen, a.pibt):
        if erg.geloest:
            A.pruefe_loesung(k, a.starts, a.ziele, erg.wege)


@pytest.mark.parametrize("seed", [0, C.SEED_MAX])
def test_seed_grenzen(seed):
    a = ev.analysiere(C.N_MIN, C.DEFAULT_KARTE, seed)
    assert a.cbs.geloest


def test_budget_ist_eine_obergrenze():
    a = ev.analysiere(C.N_MAX, "klein", C.DEFAULT_SEED, budget=50)
    assert a.cbs.verzweigt <= 50 and a.cbs.erzeugt <= 101
