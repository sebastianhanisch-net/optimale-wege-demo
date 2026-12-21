"""Draufsicht: aus Karte und Protokoll eines Laufs wird eine ganzzahlige Szene und daraus die selbstgenügende Seite.

Die Szene rechnet nichts neu: Positionen, Ziele, Marken, Vorrang, Wege und Reservierungen kommen aus dem Protokoll (`agv_verfahren.lauf(..., spur=True)`
oder ein gleich aufgebautes Wörterbuch einer Demo). Abgeleitet wird nur, seit wie vielen Takten ein Fahrzeug steht. Format in ANIMATION.md.
Teil des gemeinsamen Rechenkerns: unverändert kopieren (mit `agv_draufsicht.html`)."""

import hashlib
import json
from pathlib import Path

FORMAT = 1
MARKEN = ("kreis", "dahinter", "troedelt", "erbt", "hervor")
_VORLAGE = Path(__file__).with_name("agv_draufsicht.html")


def standzeiten(positionen) -> list:
    """Je Zustand und Fahrzeug: seit wie vielen Takten ohne Bewegung (0 = eben gefahren oder Anfang)."""
    n = len(positionen[0])
    stand = [[0] * n]
    for alt, neu in zip(positionen, positionen[1:]):
        stand.append([stand[-1][i] + 1 if neu[i] == alt[i] else 0 for i in range(n)])
    return stand


def szene(karte, spur, von: int = 0, bis: int = None, *, wege=None, marken=None, zaehler=None, untertitel: str = "", hervor: int = None) -> dict:
    """Szene für die Zustände von .. bis (einschließlich; Zustand t = Positionen nach t Takten).

    spur: dict mit 'pos' (Liste je Zustand) und wahlweise 'ziel' (None = ohne Ziel), 'fertig' (seit Takt 0 erreichte Ziele je Zustand),
          'marken' (je Zustand [[Fahrzeug, Art]], Arten in MARKEN), 'vorrang' (Nummer je Fahrzeug), 'geerbt' (Fahrzeuge je Zustand),
          'plaene' ([Takt, Wege je Fahrzeug oder None]).
    wege: feste Wege je Fahrzeug (Liste von Feldlisten, z. B. ein fertiger Plan). marken: ersetzt spur['marken'].
    zaehler: zusätzliche Zähler [[Beschriftung, [Wert je Zustand der Spur]]]. hervor: anfangs angewähltes Fahrzeug."""
    pos = spur["pos"]
    letzter = len(pos) - 1
    bis = letzter if bis is None else min(bis, letzter)
    if not 0 <= von <= bis:
        raise ValueError("leerer Ausschnitt")
    n = len(pos[0])
    if any(len(p) != n for p in pos):
        raise ValueError("Fahrzeugzahl wechselt im Protokoll")
    ausschnitt = slice(von, bis + 1)
    stand = standzeiten(pos)
    sz = {
        "format": FORMAT,
        "karte": {"b": karte.b, "h": karte.h, "frei": [list(p) for p in karte.zellen], "einbahn": [list(k) for k in karte.einbahnkanten()]},
        "n": n,
        "von": von,
        "bis": bis,
        "pos": [list(p) for p in pos[ausschnitt]],
        "steht": stand[ausschnitt],
        "untertitel": untertitel,
    }
    if "ziel" in spur:
        sz["ziel"] = [[-1 if z is None else z for z in zs] for zs in spur["ziel"][ausschnitt]]
    if "fertig" in spur:
        basis = spur["fertig"][von]
        sz["fertig"] = [f - basis for f in spur["fertig"][ausschnitt]]
    roh = spur.get("marken") if marken is None else marken
    geerbt = spur.get("geerbt")
    if roh is not None or geerbt is not None:
        je = []
        for t in range(von, bis + 1):
            liste = [list(m) for m in roh[t]] if roh is not None and t < len(roh) else []
            if geerbt is not None and t < len(geerbt):
                liste += [[i, "erbt"] for i in geerbt[t]]
            if any(art not in MARKEN or not 0 <= i < n for i, art in liste):
                raise ValueError("unbekannte Marke")
            je.append(liste)
        if any(je):
            sz["marken"] = je
    if "vorrang" in spur:
        sz["vorrang"] = [list(v) for v in spur["vorrang"][ausschnitt]]
    if "plaene" in spur:
        plaene = spur["plaene"]
        davor = [k for k, (t, _) in enumerate(plaene) if t <= von]
        ab = davor[-1] if davor else 0
        sz["plaene"] = [[t, None if p is None else [list(w) for w in p]] for t, p in plaene[ab:] if t <= bis]
    if wege is not None:
        if len(wege) != n:
            raise ValueError("je Fahrzeug ein Weg")
        sz["wege"] = [list(w) for w in wege]
    if zaehler:
        sz["zaehler"] = [[name, list(werte[ausschnitt])] for name, werte in zaehler]
    if hervor is not None:
        sz["hervor"] = hervor
    return sz


def szene_text(sz: dict) -> str:
    """Kanonische Textform (Schlüssel sortiert, ohne Leerzeichen)."""
    return json.dumps(sz, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def szene_hash(sz: dict) -> str:
    return hashlib.sha256(szene_text(sz).encode("utf-8")).hexdigest()


def seite(felder, dunkel: bool = False) -> str:
    """HTML mit ein oder zwei Feldern [(Titel, Szene), ...]; beide laufen mit einem Zeitregler."""
    if not 1 <= len(felder) <= 2:
        raise ValueError("ein oder zwei Felder")
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": sz} for titel, sz in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False)
    text = text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return _VORLAGE.read_text(encoding="utf-8").replace("__DATEN__", text)
