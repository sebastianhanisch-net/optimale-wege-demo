"""Einmalige Aufgabe: N Fahrzeuge, je ein Start und ein Ziel. Drei Wege zu einem Plan.

* `cbs`          Conflict-Based Search: jeder für sich, dann am frühesten Zusammenstoß verzweigen (optimal in der Summe der Ankunftstakte)
* `reihenfolge`  Prioritätenplanung: Fahrzeug für Fahrzeug, jedes um die Wege der vorigen herum
* `pibt_einmal`  PIBT aus dem Kern, Takt für Takt, bis alle zugleich am Ziel stehen

Ein Weg ist eine Feldliste; Eintrag t ist das Feld nach t Takten, der letzte Eintrag ist das Ziel, dort bleibt das Fahrzeug. Der Ankunftstakt ist
also len(Weg) - 1. Bewegungsregel wie in der Linie (`agv_bewegung.pruefe_takt` mit Umlauf): keine Doppelbelegung, kein Platztausch, Folgen erlaubt."""

import heapq
from dataclasses import dataclass, field
from operator import eq

from agv_bewegung import pruefe_takt
from agv_rng import Zufall
from agv_verfahren import pibt_schritt

PIBT_TAKTE = 1000


# ---------------------------------------------------------------- Aufgabe
def instanz(karte, n: int, seed: int) -> tuple:
    """(Starts, Ziele): Fahrzeug für Fahrzeug gezogen, Starts untereinander verschieden, Ziele untereinander verschieden, Ziel ungleich eigenem Start.
    Deshalb enthält der Fall mit n Fahrzeugen den mit n - 1 (gleicher Zufalls-Seed, gleiche Karte)."""
    if not 1 <= n < karte.m:
        raise ValueError("Fahrzeugzahl zwischen 1 und Feldzahl - 1")
    rng = Zufall(seed)
    starts_frei, ziele_frei = list(range(karte.m)), list(range(karte.m))
    starts, ziele = [], []
    for _ in range(n):
        s = starts_frei.pop(rng.ganz(len(starts_frei)))
        wahl = [z for z in ziele_frei if z != s]
        z = wahl[rng.ganz(len(wahl))]
        ziele_frei.remove(z)
        starts.append(s)
        ziele.append(z)
    return starts, ziele


def untere_schranke(karte, starts, ziele) -> int:
    """Summe der kürzesten Wege: kein Plan kann eine kleinere Summe der Ankunftstakte haben."""
    return sum(karte.dist(z)[s] for s, z in zip(starts, ziele))


def summe(wege) -> int:
    """Summe der Ankunftstakte."""
    return sum(len(w) - 1 for w in wege)


def auf(weg, t: int) -> int:
    """Feld zum Takt t (nach der Ankunft bleibt das Fahrzeug stehen)."""
    return weg[t] if t < len(weg) else weg[-1]


# ---------------------------------------------------------------- Einzelweg in Raum und Zeit
def einzelweg(karte, start: int, ziel: int, knoten=(), kanten=(), ab=None, andere=()):
    """Kürzester Weg (früheste endgültige Ankunft) in Raum und Zeit, None wenn es keinen gibt.

    knoten: verbotene (Takt, Feld) als Zahl Takt*m + Feld. kanten: verbotene Fahrten u -> v, die in Takt t beginnen, als (t*m + u)*m + v.
    ab: {Feld: Takt, ab dem es dauerhaft gesperrt ist}. andere: Wege der übrigen; bei gleicher Länge gewinnt der Weg mit weniger
    Zusammenstößen mit ihnen (nur Gleichstandsregel, keine Verbote)."""
    m, nach, d = karte.m, karte.nach, karte.dist(ziel)
    ab = ab or {}
    if ziel in ab:
        return None
    tmin, grenze = 0, 0                                  # frühester Takt am Ziel, letzter Takt, an dem sich noch etwas ändert
    for k in knoten:
        t, v = divmod(k, m)
        if t > grenze:
            grenze = t
        if v == ziel and t >= tmin:
            tmin = t + 1
    for k in kanten:
        t = k // (m * m) + 1
        if t > grenze:
            grenze = t
    if ab:
        grenze = max(grenze, max(ab.values()))
    belegt, parkt, fahrt = set(), {}, set()              # Zusammenstoß-Merker für die Gleichstandsregel
    for spur in andere:
        belegt |= spur[0]
        fahrt |= spur[1]
        parkt[spur[2]] = spur[3]

    offen = [(max(d[start], tmin), 0, 0, 0, start, None)]     # (f, Zusammenstöße, -Takt, Nummer, Feld, Vorgänger)
    fertig = set()
    nummer = 0
    while offen:
        eintrag = heapq.heappop(offen)
        _, stoesse, minus_t, _, a, _ = eintrag
        t = -minus_t
        schluessel = (a, t if t <= grenze else grenze + 1)
        if schluessel in fertig:
            continue
        fertig.add(schluessel)
        if a == ziel and t >= tmin:
            weg = []
            while eintrag is not None:
                weg.append(eintrag[4])
                eintrag = eintrag[5]
            return weg[::-1]
        u = t + 1
        for b in (a, *nach[a]):
            if (b, u if u <= grenze else grenze + 1) in fertig:
                continue
            if knoten and u * m + b in knoten:
                continue
            if kanten and b != a and (t * m + a) * m + b in kanten:
                continue
            if ab and b in ab and u >= ab[b]:
                continue
            s = stoesse
            if andere:
                if u * m + b in belegt:
                    s += 1
                if b in parkt and u >= parkt[b]:
                    s += 1
                if b != a and (t * m + b) * m + a in fahrt:
                    s += 1
            nummer += 1
            heapq.heappush(offen, (max(u + d[b], tmin), s, -u, nummer, b, eintrag))
    return None


# ---------------------------------------------------------------- Zusammenstöße
def spur(weg, m: int) -> tuple:
    """Ein Weg als Nachschlagemengen für die Gleichstandsregel: (belegte Takt*m+Feld vor der Ankunft, Fahrten in Gegenrichtung, Ziel, Ankunftstakt)."""
    ende = len(weg) - 1
    return (frozenset(t * m + weg[t] for t in range(ende)),
            frozenset((t * m + weg[t]) * m + weg[t + 1] for t in range(ende) if weg[t] != weg[t + 1]), weg[ende], ende)


def paar(a, b, i: int, j: int, aus: list) -> None:
    """Hängt alle Zusammenstöße der Wege a (Fahrzeug i) und b (Fahrzeug j > i) an `aus`, in sortierbarer Form:
    (Takt, 0, i, j, Feld) für dasselbe Feld, (Takt, 1, i, j, u, v) für den Platztausch, bei dem i von u nach v fährt."""
    la, lb = len(a), len(b)
    if la < lb:
        a = a + [a[-1]] * (lb - la)
    elif lb < la:
        b = b + [b[-1]] * (la - lb)
    if any(map(eq, a, b)):
        aus.extend((t, 0, i, j, v) for t, (v, w) in enumerate(zip(a, b)) if v == w)
    b1 = b[1:]
    if any(map(eq, a, b1)):
        for t, (u, w) in enumerate(zip(a, b1)):
            if u == w:
                v = a[t + 1]
                if v != u and b[t] == v:
                    aus.append((t, 1, i, j, u, v))


def _konflikt(roh: tuple) -> tuple:
    if roh is None:
        return None
    if roh[1] == 0:
        return ("feld", roh[0], roh[2], roh[3], roh[4])
    return ("tausch", roh[0], roh[2], roh[3], roh[4], roh[5])


def alle_zusammenstoesse(wege) -> list:
    aus = []
    for i in range(len(wege)):
        for j in range(i + 1, len(wege)):
            paar(wege[i], wege[j], i, j, aus)
    return aus


def zusammenstoesse(wege) -> tuple:
    """(Zahl aller Zusammenstöße, frühester) eines Satzes von Wegen. Art 'feld': (t, i, j, v); Art 'tausch': (t, i, j, u, v) mit i: u -> v.
    Je Paar gezählt, bis beide angekommen sind (in gültigen Aufgaben sind die Ziele verschieden). Frühester heißt: kleinster Takt, bei gleichem
    Takt Feld vor Tausch, dann die kleinsten Nummern."""
    liste = alle_zusammenstoesse(wege)
    return len(liste), _konflikt(min(liste, default=None))


# ---------------------------------------------------------------- Conflict-Based Search
@dataclass
class Knoten:
    """Ein Knoten des Konfliktbaums."""

    nr: int
    eltern: object                      # Knoten oder None
    verbot: tuple                       # None (Wurzel), ('feld', i, t, v) oder ('tausch', i, t, u, v)
    wege: list
    kosten: int
    stoesse: int
    konflikt: tuple
    verzweigt: int = None               # als wievielter Knoten verzweigt (1 ...), sonst None
    spuren: list = None
    liste: list = None                  # alle Zusammenstöße (nur bis zum Verzweigen)


@dataclass
class CbsErgebnis:
    geloest: bool
    wege: list                          # None, wenn das Budget nicht reicht
    kosten: int                         # Summe der Ankunftstakte der Lösung, sonst None
    schranke: int                       # bewiesene untere Schranke für das Optimum (bei Lösung das Optimum)
    verzweigt: int                      # verzweigte Knoten
    erzeugt: int                        # erzeugte Knoten einschließlich Wurzel
    baum: list = field(default_factory=list)   # [Knotenzeilen] der ersten `baum` Knoten und des Lösungswegs
    loesung: int = None                 # Knotennummer der Lösung


def verbote(knoten: Knoten, i: int, m: int) -> tuple:
    """(Feldverbote, Kantenverbote) des Fahrzeugs i auf dem Weg von der Wurzel zu diesem Knoten, in der Schreibweise von `einzelweg`."""
    felder, kanten = set(), set()
    while knoten is not None and knoten.verbot is not None:
        v = knoten.verbot
        if v[1] == i:
            if v[0] == "feld":
                felder.add(v[2] * m + v[3])
            else:
                kanten.add((v[2] * m + v[3]) * m + v[4])
        knoten = knoten.eltern
    return felder, kanten


def zweige(konflikt: tuple) -> tuple:
    """Die zwei Verbote, die einen Zusammenstoß auflösen: mindestens eines der beiden muss in jeder konfliktfreien Lösung gelten."""
    if konflikt[0] == "feld":
        _, t, i, j, v = konflikt
        return ("feld", i, t, v), ("feld", j, t, v)
    _, t, i, j, u, v = konflikt
    return ("tausch", i, t, u, v), ("tausch", j, t, v, u)


def _zeile(k: Knoten) -> dict:
    return {"nr": k.nr, "eltern": None if k.eltern is None else k.eltern.nr, "verbot": k.verbot, "kosten": k.kosten, "stoesse": k.stoesse,
            "verzweigt": k.verzweigt}


def cbs(karte, starts, ziele, budget: int = 10000, baum: int = 0) -> CbsErgebnis:
    """Bestensuche im Konfliktbaum nach (Summe, Zahl der Zusammenstöße, Entstehung). Höchstens `budget` Knoten werden verzweigt."""
    n, m = len(starts), karte.m
    wege, spuren = [], []
    for i in range(n):
        wege.append(einzelweg(karte, starts[i], ziele[i], andere=spuren))
        spuren.append(spur(wege[i], m))
    liste = alle_zusammenstoesse(wege)
    wurzel = Knoten(0, None, None, wege, summe(wege), len(liste), _konflikt(min(liste, default=None)), spuren=spuren, liste=liste)
    offen = [(wurzel.kosten, wurzel.stoesse, 0, wurzel)]
    erzeugt, verzweigt = 1, 0
    gemerkt = [wurzel] if baum else []
    schranke = wurzel.kosten
    loesung = None
    while offen:
        kosten, _, _, knoten = heapq.heappop(offen)
        schranke = kosten
        if knoten.konflikt is None:
            loesung = knoten
            break
        if verzweigt >= budget:
            break
        verzweigt += 1
        knoten.verzweigt = verzweigt
        for verbot in zweige(knoten.konflikt):
            i = verbot[1]
            kind = Knoten(erzeugt, knoten, verbot, None, 0, 0, None)
            felder, kanten = verbote(kind, i, m)
            weg = einzelweg(karte, starts[i], ziele[i], felder, kanten, andere=knoten.spuren[:i] + knoten.spuren[i + 1:])
            if weg is None:
                continue
            kind.wege = knoten.wege[:i] + [weg] + knoten.wege[i + 1:]
            kind.spuren = knoten.spuren[:i] + [spur(weg, m)] + knoten.spuren[i + 1:]
            kind.kosten = kosten - (len(knoten.wege[i]) - 1) + len(weg) - 1
            liste = [c for c in knoten.liste if c[2] != i and c[3] != i]
            for j in range(n):
                if j < i:
                    paar(kind.wege[j], weg, j, i, liste)
                elif j > i:
                    paar(weg, kind.wege[j], i, j, liste)
            kind.liste, kind.stoesse, kind.konflikt = liste, len(liste), _konflikt(min(liste, default=None))
            erzeugt += 1
            if len(gemerkt) < baum:
                gemerkt.append(kind)
            heapq.heappush(offen, (kind.kosten, kind.stoesse, kind.nr, kind))
        knoten.liste = knoten.spuren = None          # nur offene Knoten brauchen sie
    erg = CbsErgebnis(loesung is not None, None if loesung is None else loesung.wege, None if loesung is None else loesung.kosten, schranke,
                      verzweigt, erzeugt)
    if loesung is not None:
        erg.loesung = loesung.nr
    if baum:
        zeigen = {k.nr: k for k in gemerkt}
        k = loesung
        while k is not None:
            zeigen[k.nr] = k
            k = k.eltern
        erg.baum = [_zeile(zeigen[nr]) for nr in sorted(zeigen)]
    return erg


# ---------------------------------------------------------------- Reihenfolgeplanung
@dataclass
class ReihenfolgeErgebnis:
    geloest: bool
    wege: list                          # je Fahrzeug ein Weg; None für die nicht (mehr) geplanten
    kosten: int                         # nur bei Lösung
    gescheitert: int                    # erstes Fahrzeug ohne Weg (bei Lösung None)
    ordnung: list                       # die benutzte Reihenfolge
    versuche: int = 1


def reihenfolge(karte, starts, ziele, ordnung=None) -> ReihenfolgeErgebnis:
    """Ein Durchgang in der Reihenfolge `ordnung` (Voreinstellung 1 bis N). Jedes Fahrzeug nimmt den kürzesten Weg, der die Wege der vorigen
    (und ihre Ziele nach der Ankunft) meidet; im ersten Takt fährt es nicht auf das Startfeld eines noch nicht geplanten Fahrzeugs."""
    n, m = len(starts), karte.m
    ordnung = list(range(n)) if ordnung is None else list(ordnung)
    knoten, kanten, ab = set(), set(), {}
    wege = [None] * n
    ungeplant = set(starts)
    for i in ordnung:
        ungeplant.discard(starts[i])
        weg = einzelweg(karte, starts[i], ziele[i], knoten | {m + v for v in ungeplant}, kanten, ab)
        if weg is None:
            return ReihenfolgeErgebnis(False, wege, None, i, ordnung)
        wege[i] = weg
        for t in range(len(weg) - 1):
            knoten.add(t * m + weg[t])
            if weg[t] != weg[t + 1]:
                kanten.add((t * m + weg[t + 1]) * m + weg[t])
        ab[weg[-1]] = len(weg) - 1
    return ReihenfolgeErgebnis(True, wege, summe(wege), None, ordnung)


def umstellen(karte, starts, ziele, versuche: int = 30) -> ReihenfolgeErgebnis:
    """Wie `reihenfolge`, aber wer scheitert, rückt an die Spitze, höchstens `versuche` Durchgänge (Regel aus `wege-reservieren-demo`)."""
    ordnung = list(range(len(starts)))
    for k in range(1, versuche + 1):
        erg = reihenfolge(karte, starts, ziele, ordnung)
        erg.versuche = k
        if erg.geloest or k == versuche:
            return erg
        ordnung = [erg.gescheitert] + [i for i in ordnung if i != erg.gescheitert]
    return erg


def zufaellige_reihenfolgen(karte, starts, ziele, anzahl: int, seed: int) -> list:
    """`anzahl` zufällig gemischte Reihenfolgen, je ein Durchgang: Summe oder None (gescheitert)."""
    rng = Zufall(seed ^ 0x0DD0C0DE)
    aus = []
    for _ in range(anzahl):
        ordnung = rng.mischen(list(range(len(starts))))
        aus.append(reihenfolge(karte, starts, ziele, ordnung).kosten)
    return aus


# ---------------------------------------------------------------- PIBT
@dataclass
class PibtErgebnis:
    geloest: bool
    wege: list                          # bis zur endgültigen Ankunft, nur bei Lösung
    kosten: int
    takte: int                          # gerechnete Takte


def pibt_einmal(karte, starts, ziele, seed: int, max_takte: int = PIBT_TAKTE) -> PibtErgebnis:
    """PIBT mit festen Zielen. Vorrang: Takte seit dem letzten Aufenthalt am Ziel, bei Gleichstand eine feste Zufallszahl.
    Gelöst, sobald alle gleichzeitig am Ziel stehen; Ankunftstakt ist der Takt, ab dem ein Fahrzeug sein Ziel nicht mehr verlässt."""
    n = len(starts)
    rng = Zufall(seed ^ 0x9187)
    prio = [(0, rng.u64()) for _ in range(n)]
    pos, ziele = list(starts), list(ziele)
    verlauf = [pos]
    while pos != ziele and len(verlauf) <= max_takte:
        neu = pibt_schritt(karte, pos, ziele, prio, rng)
        pruefe_takt(karte, pos, neu)
        pos = neu
        verlauf.append(pos)
        prio = [(0 if pos[i] == ziele[i] else prio[i][0] + 1, prio[i][1]) for i in range(n)]
    if pos != ziele:
        return PibtErgebnis(False, None, None, len(verlauf) - 1)
    wege = []
    for i in range(n):
        ende = len(verlauf) - 1
        while ende and verlauf[ende - 1][i] == ziele[i]:
            ende -= 1
        wege.append([verlauf[t][i] for t in range(ende + 1)])
    return PibtErgebnis(True, wege, summe(wege), len(verlauf) - 1)


# ---------------------------------------------------------------- Prüfung
def pruefe_loesung(karte, starts, ziele, wege) -> None:
    """Wirft (TaktFehler oder ValueError), wenn die Wege keine gültige Lösung der einmaligen Aufgabe sind."""
    for w, s, z in zip(wege, starts, ziele):
        if w[0] != s or w[-1] != z:
            raise ValueError("Weg beginnt oder endet falsch")
    letzter = max(len(w) for w in wege) - 1
    for t in range(letzter):
        pruefe_takt(karte, [auf(w, t) for w in wege], [auf(w, t + 1) for w in wege])
