"""Handfälle für CBS, Reihenfolgeplanung und PIBT (die großen Vergleiche stehen in test_oracle_optimale_wege.py)."""

import pytest

import cbs_algorithm as A
import cbs_constants as C
from agv_bewegung import TaktFehler
from agv_karte import karte_aus_bild

# Gang aus drei Feldern mit einer Nische an der Mitte; zwei Fahrzeuge tauschen die Enden.
NISCHE = karte_aus_bild(["...", "#.#"])
L, M, R, N = (NISCHE.zelle(*p) for p in ((0, 0), (1, 0), (2, 0), (1, 1)))
STARTS, ZIELE = [L, R], [R, L]


def test_mini_instanz_optimum_sieben():
    erg = A.cbs(NISCHE, STARTS, ZIELE)
    assert erg.geloest and erg.kosten == erg.schranke == 7 == A.summe(erg.wege)
    assert sorted(len(w) - 1 for w in erg.wege) == [3, 4]          # eines 3 Takte, das andere 4 (es geht in die Nische)
    assert any(N in w for w in erg.wege)
    A.pruefe_loesung(NISCHE, STARTS, ZIELE, erg.wege)


def test_mini_instanz_keine_reihenfolge_findet_einen_plan():
    for ordnung in ([0, 1], [1, 0]):
        erg = A.reihenfolge(NISCHE, STARTS, ZIELE, ordnung)
        assert not erg.geloest and erg.kosten is None and erg.gescheitert == ordnung[1]
    um = A.umstellen(NISCHE, STARTS, ZIELE, 30)
    assert not um.geloest and um.versuche == 30


def test_mini_instanz_pibt_schafft_es_nicht():
    """Beide stehen nie gleichzeitig am Ziel (Vormessung: 0 von 100 Zufallsfolgen)."""
    for seed in range(20):
        erg = A.pibt_einmal(NISCHE, STARTS, ZIELE, seed, max_takte=200)
        assert not erg.geloest and erg.wege is None and erg.takte == 200


def test_erster_zusammenstoss_feld_vor_tausch_und_kleinster_takt():
    zahl, konflikt = A.zusammenstoesse([[0, 1, 2], [2, 1, 0]])
    assert zahl == 1 and konflikt == ("feld", 1, 0, 1, 1)
    zahl, konflikt = A.zusammenstoesse([[0, 1], [1, 0]])
    assert zahl == 1 and konflikt == ("tausch", 0, 0, 1, 0, 1)
    assert A.zusammenstoesse([[0, 1], [1, 2]]) == (0, None)        # Folgen ist erlaubt


def test_parkendes_fahrzeug_zaehlt_als_zusammenstoss():
    zahl, konflikt = A.zusammenstoesse([[1], [0, 1, 2]])
    assert zahl == 1 and konflikt == ("feld", 1, 0, 1, 1)


def test_zweige_verbieten_je_eines():
    assert A.zweige(("feld", 3, 0, 2, 7)) == (("feld", 0, 3, 7), ("feld", 2, 3, 7))
    assert A.zweige(("tausch", 3, 0, 2, 7, 8)) == (("tausch", 0, 3, 7, 8), ("tausch", 2, 3, 8, 7))


def test_budget_null_meldet_nur_die_schranke():
    erg = A.cbs(NISCHE, STARTS, ZIELE, budget=0)
    assert not erg.geloest and erg.wege is None and erg.kosten is None
    assert erg.schranke == A.untere_schranke(NISCHE, STARTS, ZIELE) == 4 and erg.verzweigt == 0


def test_schranke_waechst_mit_dem_budget_bis_zum_optimum():
    schranken = [A.cbs(NISCHE, STARTS, ZIELE, budget=b).schranke for b in (0, 1, 3, 10, 30, 100, 1000)]
    assert schranken == sorted(schranken) and schranken[0] == 4 and schranken[-1] == 7


def test_ein_knoten_genuegt_ohne_zusammenstoss():
    erg = A.cbs(NISCHE, [L], [R], baum=10)
    assert erg.geloest and erg.kosten == 2 and erg.verzweigt == 0 and erg.erzeugt == 1
    assert erg.loesung == 0 and [z["nr"] for z in erg.baum] == [0]


def test_baum_enthaelt_die_ersten_knoten_und_den_loesungsweg():
    erg = A.cbs(NISCHE, STARTS, ZIELE, baum=5)
    nummern = [z["nr"] for z in erg.baum]
    assert nummern == sorted(nummern) and nummern[:5] == [0, 1, 2, 3, 4] and erg.loesung in nummern
    je = {z["nr"]: z for z in erg.baum}
    nr = erg.loesung
    while nr:
        nr = je[nr]["eltern"]
        assert nr in je
    assert je[erg.loesung]["kosten"] == 7 and je[erg.loesung]["stoesse"] == 0
    assert all(je[z["eltern"]]["kosten"] <= z["kosten"] for z in erg.baum if z["eltern"] is not None)   # Kinder sind nie billiger


def test_instanz_ist_fuer_weniger_fahrzeuge_ein_anfangsstueck():
    karte = C.karte("linie")
    s12, z12 = A.instanz(karte, 12, 31300)
    for n in (2, 5, 8):
        assert A.instanz(karte, n, 31300) == (s12[:n], z12[:n])
    assert len(set(s12)) == len(set(z12)) == 12 and all(s != z for s, z in zip(s12, z12))


@pytest.mark.parametrize("n", [0, 4])
def test_instanz_lehnt_unsinnige_fahrzeugzahlen_ab(n):
    with pytest.raises(ValueError):
        A.instanz(NISCHE, n, 1)


def test_pruefe_loesung_findet_fehler():
    with pytest.raises(ValueError):
        A.pruefe_loesung(NISCHE, STARTS, ZIELE, [[L, M], [R, M, L]])
    with pytest.raises(TaktFehler):
        A.pruefe_loesung(NISCHE, STARTS, ZIELE, [[L, M, R], [R, M, L]])


def test_einzelweg_wartet_wenn_das_ziel_spaeter_noch_gebraucht_wird():
    m = NISCHE.m
    weg = A.einzelweg(NISCHE, L, R, knoten={4 * m + R})
    assert len(weg) - 1 == 5                                        # ankommen erst, wenn das Feld nicht mehr gebraucht wird


def test_einzelweg_ohne_weg_ist_none():
    assert A.einzelweg(NISCHE, L, R, ab={M: 1}) is None
    assert A.einzelweg(NISCHE, L, R, ab={R: 100}) is None
