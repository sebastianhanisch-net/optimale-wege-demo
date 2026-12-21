"""Protokoll, Szenen und Seite der Draufsicht; die Zeichenlogik der Seite läuft in Node durch (tests/draufsicht_pruefen.js)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import cbs_algorithm as A
import cbs_constants as C
import cbs_evaluation as ev
import cbs_szene as S
from agv_szene import seite

PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")


def _felder(n=8, karte="linie", seed=31300):
    a = ev.analysiere(n, karte, seed)
    plaene = []
    links = S.waehle_links(a)
    if links:
        plaene.append((links[0], "links", links[1]))
    if a.cbs.geloest:
        plaene.append(("CBS, optimal", "rechts", a.cbs.wege))
    return a, S.felder(C.karte(karte), a.ziele, plaene)


def test_spur_zaehlt_ankuenfte_und_fahrtakte():
    wege = [[0, 1], [5, 6, 7, 8]]
    s = S.spur([1, 8], wege, 3)
    assert s["pos"] == [[0, 5], [1, 6], [1, 7], [1, 8]]
    assert s["ziel"] == [[1, 8], [None, 8], [None, 8], [None, None]]
    assert s["fertig"] == [0, 1, 1, 2] and s["summe"] == [0, 2, 3, 4]


def test_beide_felder_haben_gleiche_starts_ziele_und_laenge():
    a, felder = _felder()
    (_, links), (titel, rechts) = felder
    assert titel == "CBS, optimal" and links["pos"][0] == rechts["pos"][0] == a.starts and links["ziel"][0] == rechts["ziel"][0]
    assert len(links["pos"]) == len(rechts["pos"])
    assert rechts["wege"] == a.cbs.wege and links["fertig"][-1] == rechts["fertig"][-1] == a.n
    assert rechts["zaehler"][0][1][-1] == a.cbs.kosten


def test_linkes_feld_weicht_aus_wenn_die_reihenfolge_scheitert():
    for seed in range(31300, 31600):
        a = ev.analysiere(6, "klein", seed, budget=50)
        if not a.reihenfolge.geloest:
            links = S.waehle_links(a)
            assert links is None or links[3] in ("umstellen", "pibt")
            return
    pytest.fail("kein Fall gefunden, in dem die feste Reihenfolge scheitert")


@pytest.mark.parametrize("dunkel", [False, True])
def test_seite_ist_vollstaendig(dunkel):
    felder = _felder()[1]
    html = seite(felder, dunkel)
    assert "__DATEN__" not in html
    daten = json.loads(re.search(r'<script id="daten" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert daten["dunkel"] is dunkel and [f["titel"] for f in daten["felder"]] == [t for t, _ in felder]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("n,karte,seed", [(8, "linie", 31300), (12, "linie", 31301), (6, "klein", 31302), (2, "klein", 31303)])
def test_seite_laeuft_in_node(tmp_path, n, karte, seed):
    pfad = tmp_path / "seite.html"
    pfad.write_text(seite(_felder(n, karte, seed)[1]), encoding="utf-8")
    aus = subprocess.run(["node", str(PRUEFER), str(pfad)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert aus.returncode == 0 and re.search(r"GESAMT: \d+ Prüfungen, 0 Fehler", aus.stdout), aus.stdout[-2000:] + aus.stderr[-2000:]
