"""End-to-end mit Streamlits AppTest: Standard, jeder Knopf, jeder Regler an beiden Grenzen, Permalink, Zahlen der Ergebniszeile."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import cbs_constants as C
import cbs_evaluation as ev

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(query=None) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _hinweise(at):
    return [e.value for e in list(at.info) + list(at.warning) + list(at.success)]


def test_standardeinstellung_zeigt_die_gerechneten_zahlen():
    at = _fresh_app()
    a = ev.analysiere(C.DEFAULT_N, C.DEFAULT_KARTE, C.DEFAULT_SEED)
    werte = {m.label: m.value for m in at.metric}
    assert werte["CBS: Summe der Ankunft"] == "%d Takte" % a.cbs.kosten
    assert werte["Feste Reihenfolge"] == "%d Takte" % a.reihenfolge.kosten
    assert werte["Verzweigte Knoten"] == ev.tausend(a.cbs.verzweigt)
    assert len(at.get("plotly_chart")) == 5 and len(at.get("download_button")) == 1
    kern = ev.verdikt_instanz(a.n, a.cbs.kosten, a.cbs.schranke, a.cbs.verzweigt, a.reihenfolge.kosten, a.reihenfolge.gescheitert, a.pibt.kosten)
    assert kern[1] in _hinweise(at)


@pytest.mark.parametrize("index", range(len(C.PRESETS) + 1))
def test_jeder_knopf_laeuft_durch(index):
    at = _fresh_app()
    assert len(at.button) == len(C.PRESETS) + 1
    at.button[index].click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("karte", list(C.KARTEN_NAMEN))
@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
def test_reglergrenzen(karte, n):
    at = _fresh_app({"n": str(n), "karte": karte})
    assert at.slider[0].value == n and at.radio[0].value == karte


def test_permalink_setzt_die_regler_und_begrenzt_unsinn():
    at = _fresh_app({"n": "5", "karte": "klein", "seed": "7"})
    assert at.slider[0].value == 5 and at.radio[0].value == "klein" and at.number_input[0].value == 7
    at = _fresh_app({"n": "999", "karte": "nix", "seed": "-3"})
    assert at.slider[0].value == C.N_MAX and at.radio[0].value == C.DEFAULT_KARTE and at.number_input[0].value == 0


def test_abbruch_wird_ehrlich_gemeldet():
    """12 Fahrzeuge auf der kleinen Fläche: CBS kommt im Live-Budget nicht durch (Seed geprüft unten)."""
    a = ev.analysiere(12, "klein", C.DEFAULT_SEED)
    assert not a.cbs.geloest
    at = _fresh_app({"n": "12", "karte": "klein"})
    werte = {m.label: m.value for m in at.metric}
    assert werte["CBS: Summe der Ankunft"] == "≥ %d Takte" % a.cbs.schranke
    assert any("ohne Lösung ab" in t for t in _hinweise(at))


def test_ein_fahrzeugpaar_ohne_zusammenstoss_meldet_leeren_baum():
    for seed in range(50):
        if ev.analysiere(2, "linie", seed).cbs.erzeugt == 1:
            break
    at = _fresh_app({"n": "2", "seed": str(seed)})
    assert any("nur aus der Wurzel" in t for t in _hinweise(at))
    assert len(at.get("plotly_chart")) == 4
