"""Aus den Plänen der Verfahren werden die Protokolle für die gemeinsame Draufsicht (agv_szene)."""

import cbs_algorithm as A
from agv_szene import szene


def spur(ziele, wege, takte: int) -> dict:
    """Protokoll über `takte` Takte: nach seiner Ankunft hat ein Fahrzeug kein Ziel mehr (Raute in der Draufsicht) und bleibt stehen."""
    ankunft = [len(w) - 1 for w in wege]
    return {
        "pos": [[A.auf(w, t) for w in wege] for t in range(takte + 1)],
        "ziel": [[None if t >= ankunft[i] else z for i, z in enumerate(ziele)] for t in range(takte + 1)],
        "fertig": [sum(1 for a in ankunft if t >= a) for t in range(takte + 1)],
        "summe": [sum(min(t, a) for a in ankunft) for t in range(takte + 1)],
    }


def felder(karte, ziele, plaene) -> list:
    """[(Titel, Untertitel, Wege)] -> [(Titel, Szene)]; alle Szenen haben dieselbe Länge (die längste Ankunft)."""
    takte = max(len(w) - 1 for _, _, wege in plaene for w in wege)
    aus = []
    for titel, untertitel, wege in plaene:
        s = spur(ziele, wege, takte)
        aus.append((titel, szene(karte, s, wege=wege, zaehler=[["Fahrtakte bisher", s["summe"]]], untertitel=untertitel)))
    return aus


def waehle_links(a) -> tuple:
    """Plan für das linke Feld: die feste Reihenfolge, sonst die umgestellte, sonst PIBT; None, wenn keines davon einen Plan hat.
    Rückgabe (Titel, Wege, Summe, Kennung)."""
    if a.reihenfolge.geloest:
        return "Feste Reihenfolge (1 bis %d)" % a.n, a.reihenfolge.wege, a.reihenfolge.kosten, "reihenfolge"
    if a.umstellen.geloest:
        return "Reihenfolge umgestellt", a.umstellen.wege, a.umstellen.kosten, "umstellen"
    if a.pibt.geloest:
        return "PIBT, Takt für Takt", a.pibt.wege, a.pibt.kosten, "pibt"
    return None
