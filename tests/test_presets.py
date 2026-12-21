"""Presets: Vollständigkeit, gültige Werte, und jedes Preset zeigt wirklich das, was sein Name sagt."""

import pytest

import cbs_constants as C
import cbs_evaluation as ev
import cbs_presets as P

NAMEN = list(C.PRESETS)


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_bounds():
    for preset in C.PRESETS.values():
        assert C.N_MIN <= preset["n"] <= C.N_MAX and preset["karte"] in C.KARTEN_NAMEN and 0 <= preset["seed"] <= C.SEED_MAX


def test_default_preset_equals_the_default_settings():
    assert C.PRESETS[NAMEN[0]] == {"n": C.DEFAULT_N, "karte": C.DEFAULT_KARTE, "seed": C.DEFAULT_SEED}


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def _verdikt(name):
    a = ev.analysiere(C.PRESETS[name]["n"], C.PRESETS[name]["karte"], C.PRESETS[name]["seed"])
    return a, ev.verdikt_instanz(a.n, a.cbs.kosten, a.cbs.schranke, a.cbs.verzweigt, a.reihenfolge.kosten, a.reihenfolge.gescheitert, a.pibt.kosten)


def test_standard_reihenfolge_kostet_takte():
    a, (kind, text) = _verdikt(NAMEN[0])
    assert kind == "success" and "**11 Takte mehr**" in text and "(111 statt 100, 11,0 %)" in text
    assert a.cbs.verzweigt == 91 and a.pibt.kosten == 105 and a.schranke_wege == 96


def test_reihenfolge_findet_keinen_plan():
    a, (kind, text) = _verdikt(NAMEN[1])
    assert kind == "warning" and "**keinen Plan**" in text and "**46 Takte**" in text
    assert a.cbs.geloest and not a.reihenfolge.geloest


def test_eng_grosser_unterschied():
    a, (kind, text) = _verdikt(NAMEN[2])
    assert kind == "success" and "(70 statt 43, 62,8 %)" in text and a.cbs.verzweigt == 331


def test_kein_unterschied():
    a, (kind, text) = _verdikt(NAMEN[3])
    assert kind == "info" and "**nichts**" in text and a.cbs.kosten == a.reihenfolge.kosten == 129


def test_zu_schwer_fuer_das_budget():
    a, (kind, text) = _verdikt(NAMEN[4])
    assert kind == "warning" and not a.cbs.geloest and a.cbs.verzweigt == C.BUDGET_LIVE
    assert "Plan mit 200 Takten" in text and a.cbs.schranke >= a.schranke_wege == 184


@pytest.mark.parametrize("name", NAMEN)
def test_jedes_preset_hat_eine_draufsicht(name):
    import cbs_szene as S

    a, _ = _verdikt(name)
    assert S.waehle_links(a) is not None
