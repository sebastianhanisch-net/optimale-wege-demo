"""Vorgerechnete Messreihe (data/messung.json, erzeugt von tools/vorrechnen.py) und ihre Zusammenfassungen."""

import json
from functools import lru_cache
from pathlib import Path
from statistics import median

import cbs_constants as C

PFAD = Path(__file__).resolve().parent / "data" / "messung.json"
SPALTEN = ("seed", "schranke_wege", "cbs", "schranke", "verzweigt", "reihenfolge", "umstellen", "pibt")   # -1 = nicht gelöst


@lru_cache(maxsize=1)
def laden() -> dict:
    return json.loads(PFAD.read_text(encoding="utf-8"))


def faelle(karte: str, n: int) -> list:
    """Die einzelnen Instanzen als Wörterbücher."""
    return [dict(zip(SPALTEN, z)) for z in laden()["faelle"][karte][str(n)]]


def quantil(werte, anteil: float):
    """Unteres Quantil ohne Interpolation: kleinster Wert, unter oder auf dem mindestens `anteil` der Werte liegen."""
    s = sorted(werte)
    k = max(0, -int(-anteil * len(s) // 1) - 1)
    return s[min(k, len(s) - 1)]


def ueber_prozent(kosten: int, optimum: int) -> float:
    """Mehr Fahrtakte als das Optimum, in Prozent des Optimums."""
    return 100.0 * (kosten - optimum) / optimum


def verfahren_zeile(zeilen: list, verfahren: str) -> dict:
    """Vergleich eines Verfahrens ('reihenfolge', 'umstellen', 'pibt') mit dem Optimum über die Fälle, die CBS gelöst hat."""
    geloest = [z for z in zeilen if z["cbs"] >= 0]
    da = [z for z in geloest if z[verfahren] >= 0]
    mehr = [ueber_prozent(z[verfahren], z["cbs"]) for z in da]
    scheitert = len(geloest) - len(da)
    schlecht = scheitert + sum(1 for p in mehr if p > C.SCHWELLE_SCHLECHT)
    return {
        "faelle": len(geloest),
        "scheitert": scheitert,
        "optimal": sum(1 for z in da if z[verfahren] == z["cbs"]),
        "median": median(mehr) if mehr else None,
        "p90": quantil(mehr, 0.9) if mehr else None,
        "max": max(mehr) if mehr else None,
        "schlecht": schlecht,
        "anteil_schlecht": 100.0 * schlecht / len(geloest) if geloest else None,
    }


def zusammenfassung(karte: str, n: int) -> dict:
    """Kennzahlen aller Fälle einer Karte und Fahrzeugzahl."""
    zeilen = faelle(karte, n)
    knoten = [z["verzweigt"] for z in zeilen]
    geloest = sum(1 for z in zeilen if z["cbs"] >= 0)
    return {
        "karte": karte,
        "n": n,
        "faelle": len(zeilen),
        "geloest": geloest,
        "geloest_live": sum(1 for z in zeilen if z["cbs"] >= 0 and z["verzweigt"] <= C.BUDGET_LIVE),   # gleicher Rechenweg, kleineres Budget
        "anteil_geloest": 100.0 * geloest / len(zeilen),
        "knoten_mittel": sum(knoten) / len(knoten),
        "knoten_median": median(knoten),
        "knoten_p90": quantil(knoten, 0.9),
        "knoten_max": max(knoten),
        "ohne_konflikt": sum(1 for z in zeilen if z["verzweigt"] == 0),
        "reihenfolge": verfahren_zeile(zeilen, "reihenfolge"),
        "umstellen": verfahren_zeile(zeilen, "umstellen"),
        "pibt": verfahren_zeile(zeilen, "pibt"),
    }


@lru_cache(maxsize=None)
def reihe(karte: str) -> tuple:
    """Zusammenfassungen für alle Fahrzeugzahlen der Messreihe."""
    return tuple(zusammenfassung(karte, n) for n in C.N_MESSUNG)
