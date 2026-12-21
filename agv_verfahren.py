"""Die vier Regeln der Linie und eine Simulationsschleife.

* 'warten'      kürzester Weg, bei belegtem Nachbarfeld warten
* 'ausweichen'  wie warten, aber nach `geduld` Takten ein neuer Weg um die gerade belegten Felder herum
* 'fenster'     nacheinander je Fahrzeug ein Weg in Raum und Zeit über `fenster` Takte mit Reservierungen, alle `neu_alle` Takte neu
* 'pibt'        PIBT (Okumura u. a.): Vorrang nach Wartezeit mit Vererbung und Zurücknehmen, Entscheidung je Takt

Verkehrsordnung (frei, Einbahn, Rechtsverkehr) ist Sache der Karte. Zufall, Reihenfolge der Ziehungen und Gleichstände sind dieselben wie in der
Vormessung, deren Läufe `lauf` exakt nachrechnet. Teil des gemeinsamen Rechenkerns: unverändert kopieren."""

import heapq
from collections import deque
from dataclasses import dataclass, field

from agv_bewegung import (ausfuehren, blockierende_kreise, festsitzende, festsitzende_mit_umweg, pruefe_takt, wartende_dahinter)
from agv_rng import Zufall

VERFAHREN = ("warten", "ausweichen", "fenster", "pibt")
NEUSTARTS = ("vorn", "zufall")


# ---------------------------------------------------------------- Zielvergabe
class Zufallsziele:
    """Voreinstellung: jedes Fahrzeug hat eine eigene Zufallsfolge; ein erreichtes Ziel wird sofort durch ein anderes Feld ersetzt.
    Gleicher Zufalls-Seed heißt gleiche Auftragsfolge je Fahrzeug, unabhängig vom Verfahren (auf Karten gleicher Feldzahl)."""

    def __init__(self, karte, n: int, seed: int):
        self.m = karte.m
        self.folgen = [Zufall(seed * 1000003 + i) for i in range(n)]

    def vergib(self, frei, pos, ziele, takt):
        """Aufruf je Takt mit den Fahrzeugen ohne Ziel (nach den Ankünften); Rückgabe {Fahrzeug: Feld}. Fehlende bleiben ohne Ziel stehen."""
        neu = {}
        for i in frei:
            z = pos[i]
            while z == pos[i]:
                z = self.folgen[i].ganz(self.m)
            neu[i] = z
        return neu


class FesteZiele:
    """Je Fahrzeug eine vorgegebene Zielfolge; ist sie abgearbeitet, bleibt das Fahrzeug ohne Ziel (es steht bzw. weicht nur aus)."""

    def __init__(self, folgen):
        self.folgen = [deque(f) for f in folgen]

    def vergib(self, frei, pos, ziele, takt):
        return {i: self.folgen[i].popleft() for i in frei if i < len(self.folgen) and self.folgen[i]}


# ---------------------------------------------------------------- ausweichen
def umweg(nach, start: int, ziel: int, gesperrt):
    """Kürzester Weg (ohne das Startfeld) um die gesperrten Felder; das Zielfeld darf belegt sein. None, wenn es keinen gibt."""
    vor = {start: None}
    q = deque([start])
    while q:
        a = q.popleft()
        if a == ziel:
            weg = []
            while a != start:
                weg.append(a)
                a = vor[a]
            return weg[::-1]
        for b in nach[a]:
            if b not in vor and (b not in gesperrt or b == ziel):
                vor[b] = a
                q.append(b)
    return None


# ---------------------------------------------------------------- Fensterplanung
def fensterplan(karte, pos, ziele, ordnung, fenster: int = 10, max_neustarts: int = 30, neustart: str = "vorn", rng=None):
    """Prioritätenplanung mit Reservierungen über `fenster` Takte.

    Jedes Fahrzeug bekommt nacheinander (Reihenfolge `ordnung`) einen Weg plaene[i][0..fenster], der weder ein reserviertes Feld zur selben
    Zeit noch eine Kante in Gegenrichtung nutzt. Scheitert eines, rückt es an die Spitze ('vorn') bzw. die Reihenfolge wird neu gemischt
    ('zufall', braucht rng); höchstens `max_neustarts` Versuche. Rückgabe (plaene oder None, ordnung, gescheiterte Versuche)."""
    nach = karte.nach
    ordnung = list(ordnung)
    for versuch in range(max_neustarts):
        ecken, kanten, plaene = set(), set(), [None] * len(pos)
        ungeplant = {pos[i] for i in range(len(pos))}
        fehler = None
        for i in ordnung:
            ungeplant.discard(pos[i])
            z = pos[i] if ziele[i] is None else ziele[i]
            d = karte.dist(z)
            start = (pos[i], 0)
            offen = [(d[pos[i]], 0, pos[i])]
            vor = {start: None}
            ende = None
            while offen:
                _, t, a = heapq.heappop(offen)
                if t == fenster:
                    ende = (a, t)
                    break
                for b in (a, *nach[a]):
                    s = (b, t + 1)
                    if s in vor or (b, t + 1) in ecken or (b, a, t) in kanten:
                        continue
                    if t == 0 and b != a and b in ungeplant:       # im ersten Takt nicht auf noch ungeplante Fahrzeuge
                        continue
                    vor[s] = (a, t)
                    heapq.heappush(offen, (t + 1 + d[b], t + 1, b))
            if ende is None:
                fehler = i
                break
            weg = []
            while ende:
                weg.append(ende[0])
                ende = vor[ende]
            weg.reverse()
            plaene[i] = weg
            for t, a in enumerate(weg):
                ecken.add((a, t))
                if t + 1 < len(weg):
                    kanten.add((a, weg[t + 1], t))
        if fehler is None:
            return plaene, ordnung, versuch
        if neustart == "zufall":
            rng.mischen(ordnung)
        else:
            ordnung.remove(fehler)
            ordnung.insert(0, fehler)
    return None, ordnung, max_neustarts


# ---------------------------------------------------------------- PIBT
def pibt_reihenfolge(prio) -> list:
    """Fahrzeuge vom höchsten zum niedrigsten Vorrang: längste Zeit seit dem letzten Ziel zuerst, bei Gleichstand die kleinere Zufallszahl."""
    return sorted(range(len(prio)), key=lambda i: (-prio[i][0], prio[i][1]))


def pibt_schritt(karte, pos, ziele, prio, rng, erbe=None) -> list:
    """Ein Takt PIBT. prio[i] = (Takte seit dem letzten Ziel, feste Zufallszahl). `erbe` (Liste) sammelt (Schiebender, Geschobener)."""
    nach = karte.nach
    n = len(pos)
    belegt = {p: i for i, p in enumerate(pos)}
    neu = [None] * n
    vergeben = set()

    def waehle(i, von):
        kandidaten = [pos[i], *nach[pos[i]]]
        rng.mischen(kandidaten)
        d = karte.dist(pos[i] if ziele[i] is None else ziele[i])
        kandidaten.sort(key=d.__getitem__)
        for c in kandidaten:
            if c in vergeben or (von is not None and c == pos[von]):
                continue
            neu[i] = c
            vergeben.add(c)
            j = belegt.get(c)
            if j is not None and j != i and neu[j] is None:
                if erbe is not None:
                    erbe.append((i, j))
                if not waehle(j, i):
                    continue                        # c bleibt vergeben: j steht jetzt darauf
            return True
        neu[i] = pos[i]
        vergeben.add(pos[i])
        return False

    for i in pibt_reihenfolge(prio):
        if neu[i] is None:
            waehle(i, None)
    return neu


# ---------------------------------------------------------------- Simulation
@dataclass
class Ergebnis:
    """Kennzahlen eines Laufs; `durchsatz` = erreichte Ziele je Takt in den Takten warm .. schritte-1."""

    verfahren: str
    n: int
    seed: int
    takte: int                          # gerechnete Takte (kleiner als schritte nur bei stop_bei_stillstand)
    durchsatz: float
    erreicht: int                       # erreichte Ziele nach der Einschwingzeit
    erreicht_gesamt: int
    stillstand: int = None              # erster Takt, vor dem Fahrzeuge beweisbar dauerhaft festsitzen (nur warten und ausweichen)
    kreis: tuple = ()                   # die Fahrzeuge des ersten solchen Wartekreises in Fahrtreihenfolge
    fest: tuple = ()                    # am Ende beweisbar festsitzende Fahrzeuge
    plan_fehlschlaege: int = 0          # Fensterplanungen ohne Ergebnis (alle stehen dann einen Takt)
    umwege: int = 0                     # neu berechnete Umwege
    wartetakte: int = 0                 # Fahrzeug-Takte mit Ziel und ohne Bewegung nach der Einschwingzeit
    laengste_anfahrt: int = 0           # längste Zeit (Takte), die ein Ziel offen war, auch am Ende noch offene
    pos: list = field(default_factory=list)
    ziele: list = field(default_factory=list)
    spur: dict = None


def lauf(karte, verfahren: str, n: int, seed: int, schritte: int = 800, warm: int = 200, *, folge: str = "umlauf", geduld: int = 3,
         fenster: int = 10, neu_alle: int = 5, neustart: str = "vorn", max_neustarts: int = 30, zielvergabe=None, start=None,
         spur: bool = False, pruefen: bool = True, stop_bei_stillstand: bool = False) -> Ergebnis:
    """Rechnet `schritte` Takte mit `n` Fahrzeugen.

    folge 'umlauf' oder 'zone' (Blockregelung; nur warten und ausweichen). zielvergabe: Objekt mit vergib(frei, pos, ziele, takt) -> {i: Feld}
    (darf auch Ziele beschäftigter Fahrzeuge ändern). start: Startfelder statt der gemischten. spur=True liefert das Protokoll je Takt."""
    if verfahren not in VERFAHREN:
        raise ValueError("unbekanntes Verfahren: %r" % verfahren)
    if folge not in ("umlauf", "zone"):
        raise ValueError("folge ist 'umlauf' oder 'zone'")
    if folge == "zone" and verfahren in ("fenster", "pibt"):
        raise ValueError("Fensterplanung und PIBT setzen Umlauf voraus")
    if not 1 <= n <= karte.m:
        raise ValueError("Fahrzeugzahl zwischen 1 und der Zahl der Felder")
    if not 0 <= warm < schritte:
        raise ValueError("Einschwingzeit kürzer als der Lauf")
    if not 1 <= neu_alle <= fenster:
        raise ValueError("Neuplanung alle 1 bis `fenster` Takte")
    if neustart not in NEUSTARTS:
        raise ValueError("neustart ist 'vorn' oder 'zufall'")
    nach = karte.nach
    umlauf = folge == "umlauf"
    rng = Zufall(seed)
    pos = rng.mischen(list(range(karte.m)))[:n]
    if start is not None:
        if len(start) != n or len(set(start)) != n:
            raise ValueError("start braucht n verschiedene Felder")
        pos = list(start)
    vergabe = Zufallsziele(karte, n, seed) if zielvergabe is None else zielvergabe
    ziele = [None] * n
    seit = [0] * n                                      # Takt, in dem das Ziel vergeben wurde
    laengste = 0

    def zuteilen(takt):
        frei = [i for i in range(n) if ziele[i] is None]
        if not frei and zielvergabe is None:
            return ()
        neu_ziele = vergabe.vergib(frei, list(pos), list(ziele), takt)
        for i, z in neu_ziele.items():
            ziele[i] = z
            seit[i] = takt
        return neu_ziele

    zuteilen(0)
    prio = [(0, rng.u64()) for _ in range(n)]
    rng_ordnung = Zufall(seed ^ 0x5EED0F0D)             # eigene Folge für neustart='zufall'
    warte = [0] * n
    weg = [None] * n
    plaene, p_t, ordnung = None, 0, list(range(n))
    erg = Ergebnis(verfahren, n, seed, schritte, 0.0, 0, 0)
    fest = set()
    fertig, gesamt = 0, 0
    protokoll = None
    if spur:
        protokoll = {"pos": [list(pos)], "ziel": [list(ziele)], "fertig": [0], "wunsch": [], "marken": []}
        if verfahren == "pibt":
            protokoll["vorrang"] = [_raenge(prio)]
            protokoll["geerbt"] = [[]]
        if verfahren == "fenster":
            protokoll["plaene"] = []

    for t in range(schritte):
        erbe = [] if (spur and verfahren == "pibt") else None
        marken = []
        if verfahren == "pibt":
            neu = pibt_schritt(karte, pos, ziele, prio, rng, erbe)
        elif verfahren == "fenster":
            if plaene is None or p_t >= neu_alle:
                plaene, ordnung, _ = fensterplan(karte, pos, ziele, ordnung, fenster, max_neustarts, neustart, rng_ordnung)
                p_t = 0
                if plaene is None:
                    erg.plan_fehlschlaege += 1
                if spur:
                    protokoll["plaene"].append([t, None if plaene is None else [list(p) for p in plaene]])
            if plaene is None:
                neu = list(pos)
            else:
                p_t += 1
                neu = [plaene[i][p_t] for i in range(n)]
        else:
            wunsch = []
            for i in range(n):
                a, z = pos[i], ziele[i]
                if z is None:
                    weg[i] = None
                    wunsch.append(a)
                    continue
                if verfahren == "ausweichen" and warte[i] >= geduld:
                    w = umweg(nach, a, z, set(pos))
                    if w:
                        weg[i], warte[i] = w, 0
                        erg.umwege += 1
                if weg[i] and weg[i][0] in nach[a]:
                    wunsch.append(weg[i][0])
                else:
                    weg[i] = None
                    d = karte.dist(z)
                    wunsch.append(next((b for b in nach[a] if d[b] == d[a] - 1), a))
            neu = ausfuehren(pos, wunsch, umlauf)
            letzter = (pos, wunsch, list(ziele))
            if spur or erg.stillstand is None:
                if blockierende_kreise(pos, wunsch, umlauf):
                    fest = _fest(karte, verfahren, pos, wunsch, ziele, umlauf)
                    if fest:
                        kreise = [k for k in blockierende_kreise(pos, wunsch, umlauf) if all(i in fest for i in k)]
                        if erg.stillstand is None:
                            erg.stillstand = t
                            erg.kreis = tuple(kreise[0]) if kreise else ()
                        if spur:
                            im_kreis = {i for k in kreise for i in k}
                            marken = [[i, "kreis" if i in im_kreis else "dahinter"] for i in sorted(fest)]
                else:
                    fest = set()
            if spur:
                protokoll["wunsch"].append(wunsch)
        if pruefen:
            pruefe_takt(karte, pos, neu, umlauf)
        for i in range(n):
            if neu[i] == pos[i]:
                warte[i] += 1
                if t >= warm and ziele[i] is not None:
                    erg.wartetakte += 1
            else:
                warte[i] = 0
                if weg[i] and weg[i][0] == neu[i]:
                    weg[i] = weg[i][1:] or None
        pos = neu
        erreicht = 0
        for i in range(n):
            if ziele[i] is not None and pos[i] == ziele[i]:
                erreicht += 1
                laengste = max(laengste, t + 1 - seit[i])
                ziele[i] = None
                weg[i] = None
                prio[i] = (0, prio[i][1])
                if verfahren == "fenster" and p_t >= 2:
                    plaene = None
            elif ziele[i] is not None:
                prio[i] = (prio[i][0] + 1, prio[i][1])
        gesamt += erreicht
        if t >= warm:
            fertig += erreicht
        geaendert = zuteilen(t + 1)
        for i in geaendert:
            weg[i] = None
        if spur:
            protokoll["marken"].append(marken)
            protokoll["pos"].append(list(pos))
            protokoll["ziel"].append(list(ziele))
            protokoll["fertig"].append(gesamt)
            if verfahren == "pibt":
                protokoll["vorrang"].append(_raenge(prio))
                protokoll["geerbt"].append(sorted({j for _, j in erbe}))
        if stop_bei_stillstand and erg.stillstand is not None:
            erg.takte = t + 1
            break

    for i in range(n):
        if ziele[i] is not None:
            laengste = max(laengste, erg.takte - seit[i])
    erg.erreicht, erg.erreicht_gesamt = fertig, gesamt
    erg.durchsatz = fertig / (erg.takte - warm) if erg.takte > warm else 0.0
    if erg.stillstand is not None and not spur:          # Stand am Ende: es können seit dem Nachweis Fahrzeuge dazugekommen sein
        fest = _fest(karte, verfahren, *letzter, umlauf)
    erg.fest = tuple(sorted(fest))
    erg.laengste_anfahrt = laengste
    erg.pos, erg.ziele = list(pos), list(ziele)
    if spur:
        protokoll["marken"].append(list(protokoll["marken"][-1]) if protokoll["marken"] else [])
        protokoll["kreis"] = None if erg.stillstand is None else {"takt": erg.stillstand, "fahrzeuge": list(erg.kreis)}
        erg.spur = protokoll
    return erg


def _fest(karte, verfahren, pos, wunsch, ziele, umlauf) -> set:
    """Beweisbar dauerhaft festsitzende Fahrzeuge in diesem Takt (Regel je nach Verfahren)."""
    if verfahren == "warten":
        return festsitzende(pos, wunsch, umlauf)
    return festsitzende_mit_umweg(karte, pos, wunsch, ziele, umlauf)


def _raenge(prio) -> list:
    """Vorrangnummer je Fahrzeug: 1 = höchster Vorrang."""
    raenge = [0] * len(prio)
    for k, i in enumerate(pibt_reihenfolge(prio)):
        raenge[i] = k + 1
    return raenge


__all__ = ["VERFAHREN", "Ergebnis", "FesteZiele", "Zufallsziele", "fensterplan", "lauf", "pibt_reihenfolge", "pibt_schritt", "umweg",
           "wartende_dahinter"]
