"""Der kopierte Rechenkern der Linie ist unverändert: LF-normalisiertes SHA-256 als Konstanten (Quelle: agv-planung/kern, gibt es in der CI nicht).
Fehlt die Quelle, überspringt sich nur der Vergleich mit ihr; die gespeicherte Summe wird immer geprüft."""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SUMMEN = {
    "agv_rng.py": "825a425820b79d66ff25eaadab57e10d98eebe7762407e22479cbefdf5ca505d",
    "agv_karte.py": "542eda42e0123bac8e703d8d387af64ddcce6d78dc2082fa1ea31d4477b911f0",
    "agv_bewegung.py": "99b22b46912c5d3a194f98207d6bafb31b5761c6579e2fbf2141d04ddbed2a54",
    "agv_verfahren.py": "2666243c02733ecd3f79bc35dfffb2866346b96b648c2865de65d87a8a078479",
    "agv_szene.py": "4184d127497de4d91563460cc37ee206fc54e7f20d1b6649ed6dd7a0ee70b011",
    "agv_draufsicht.html": "6de6b297d67d598411e0651c156f25f491f6ab4ffbadce1d33f600454ef7b723",
    "ANIMATION.md": "3c44fec055a5c90c63ed0a17f9ae559572bf3c3e701184d62c20cd6610dab3ce",
    "tests/draufsicht_pruefen.js": "0067d80c4e19fb0abe6339954cf18931aba861b6a7407331109dc3dd944365d7",
}


def _summe(pfad):
    return hashlib.sha256(pfad.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


@pytest.mark.parametrize("name", sorted(SUMMEN))
def test_kopierte_datei_ist_unveraendert(name):
    assert _summe(ROOT / name) == SUMMEN[name]


@pytest.mark.parametrize("name", sorted(SUMMEN))
def test_kopie_gleicht_der_quelle(name):
    quelle = ROOT.parent / "agv-planung" / "kern" / Path(name).name
    if not quelle.is_file():
        pytest.skip("Quelle agv-planung/kern gibt es hier nicht")
    assert _summe(ROOT / name) == _summe(quelle)
