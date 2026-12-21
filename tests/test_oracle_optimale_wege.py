"""Orakel mit anderem Rechenweg (DEMO-PLAYBOOK §12).

1. CBS gegen die gemeinsame Zustandssuche: ein Zustand ist (Felder aller Fahrzeuge, wer fertig ist), jeder Takt kostet die Zahl der Fahrzeuge,
   die noch nicht fertig sind; fertig darf ein Fahrzeug nur auf seinem Ziel werden und bleibt dort stehen. Die kleinsten Kosten sind genau die
   kleinste Summe der Ankunftstakte. Die Suche benutzt weder den Konfliktbaum noch den Einzelweg noch `karte.dist`.
2. Einzelweg und Reihenfolgeplanung gegen eine Schicht-für-Schicht-Suche (Menge der zum Takt t erreichbaren Felder).
3. Jede Lösung gegen eine eigene Takt-Prüfung.
"""

import heapq
import itertools
import random
from collections import deque

import pytest

import cbs_algorithm as A
from agv_karte import karte_aus_bild, karte_gitter

KARTEN = {
    "nische": ["...", "#.#"],            # Gang aus 3 Feldern, Nische an der Mitte
    "ring": ["...", ".#.", "..."],
    "offen": ["...", "...", "..."],
    "haken": ["....", ".#.#", "...."],
    "kamm": ["#.#.#", ".....", "#.#.#"],
}


def abstand(karte, ziel):
    """Eigene Breitensuche (auf diesen ungerichteten Karten)."""
    d = {ziel: 0}
    q = deque([ziel])
    while q:
        a = q.popleft()
        for b in karte.nach[a]:
            if b not in d:
                d[b] = d[a] + 1
                q.append(b)
    return d


def gemeinsame_suche(karte, starts, ziele):
    n = len(starts)
    d = [abstand(karte, z) for z in ziele]
    alle = (1 << n) - 1
    start = (tuple(starts), 0)
    beste = {start: 0}
    offen = [(sum(d[i][starts[i]] for i in range(n)), 0, start)]
    while offen:
        _, g, zustand = heapq.heappop(offen)
        if g > beste[zustand]:
            continue
        pos, fertig = zustand
        if fertig == alle:
            return g
        kosten = g + sum(1 for i in range(n) if not fertig >> i & 1)
        wahl = [(pos[i],) if fertig >> i & 1 else (pos[i], *karte.nach[pos[i]]) for i in range(n)]
        for neu in itertools.product(*wahl):
            if len(set(neu)) < n or any(neu[i] == pos[j] and neu[j] == pos[i] for i in range(n) for j in range(i + 1, n) if pos[i] != neu[i]):
                continue
            da = [i for i in range(n) if not fertig >> i & 1 and neu[i] == ziele[i]]
            for r in range(len(da) + 1):
                for auswahl in itertools.combinations(da, r):
                    f = fertig | sum(1 << i for i in auswahl)
                    z = (neu, f)
                    if z not in beste or kosten < beste[z]:
                        beste[z] = kosten
                        h = sum(d[i][neu[i]] if neu[i] != ziele[i] else 0 for i in range(n) if not f >> i & 1)
                        heapq.heappush(offen, (kosten + h, kosten, z))
    return None


def schichten(karte, start, ziel, knoten=(), kanten=(), ab=None, horizont=400):
    """Früheste endgültige Ankunft: Menge der erreichbaren Felder Takt für Takt. knoten/kanten in Klarschrift: (t, v) und (t, u, v)."""
    ab = ab or {}
    if ziel in ab:
        return None
    frueh = max([t + 1 for t, v in knoten if v == ziel], default=0)
    menge = {start}
    for t in range(horizont):
        if t >= frueh and ziel in menge:
            return t
        menge = {b for a in menge for b in (a, *karte.nach[a])
                 if (t + 1, b) not in knoten and (t, a, b) not in kanten and not (b in ab and t + 1 >= ab[b])}
        if not menge:
            return None
    return None


def pruefe(karte, starts, ziele, wege):
    lang = max(len(w) for w in wege)
    voll = [w + [w[-1]] * (lang - len(w)) for w in wege]
    for i, w in enumerate(voll):
        assert w[0] == starts[i] and w[-1] == ziele[i]
        assert all(b == a or b in karte.nach[a] for a, b in zip(w, w[1:]))
    for t in range(lang):
        assert len({w[t] for w in voll}) == len(voll)
    for t in range(lang - 1):
        for a, b in itertools.combinations(voll, 2):
            assert not (a[t] != a[t + 1] and a[t] == b[t + 1] and a[t + 1] == b[t])


def test_orakel_an_der_mini_instanz_von_hand():
    """Zwei Fahrzeuge tauschen die Enden eines Gangs mit Nische: eines braucht 3 Takte, das andere 4."""
    karte = karte_aus_bild(["...", "#.#"])
    links, rechts = karte.zelle(0, 0), karte.zelle(2, 0)
    assert gemeinsame_suche(karte, [links, rechts], [rechts, links]) == 7


FAELLE = [(name, n, seed) for name in KARTEN for n, anzahl in ((2, 24), (3, 16)) for seed in range(anzahl)]


@pytest.mark.parametrize("name,n,seed", FAELLE)
def test_cbs_gegen_gemeinsame_suche(name, n, seed):
    karte = karte_aus_bild(KARTEN[name])
    starts, ziele = A.instanz(karte, n, seed)
    optimum = gemeinsame_suche(karte, starts, ziele)
    if optimum is None:                                   # unlösbar (etwa: auf einem Ring kann keiner überholen): CBS darf nichts melden
        assert not A.cbs(karte, starts, ziele, budget=200).geloest
        return
    erg = A.cbs(karte, starts, ziele, budget=20000)
    assert erg.geloest and erg.kosten == erg.schranke == optimum == A.summe(erg.wege)
    pruefe(karte, starts, ziele, erg.wege)
    A.pruefe_loesung(karte, starts, ziele, erg.wege)
    for andere in (A.reihenfolge(karte, starts, ziele), A.umstellen(karte, starts, ziele), A.pibt_einmal(karte, starts, ziele, seed)):
        if andere.geloest:
            assert andere.kosten >= optimum
            pruefe(karte, starts, ziele, andere.wege)


@pytest.mark.parametrize("seed", range(120))
def test_einzelweg_mit_verboten_gegen_schichtsuche(seed):
    rng = random.Random(seed)
    karte = karte_aus_bild(KARTEN[rng.choice(sorted(KARTEN))])
    m = karte.m
    start, ziel = rng.sample(range(m), 2)
    knoten = {(rng.randrange(1, 9), rng.randrange(m)) for _ in range(rng.randrange(0, 12))}
    kanten = set()
    for _ in range(rng.randrange(0, 12)):
        u = rng.randrange(m)
        kanten.add((rng.randrange(0, 8), u, rng.choice(karte.nach[u])))
    ab = {rng.randrange(m): rng.randrange(1, 9)} if seed % 3 == 0 else {}
    ab.pop(start, None)
    erwartet = schichten(karte, start, ziel, knoten, kanten, ab)
    weg = A.einzelweg(karte, start, ziel, {t * m + v for t, v in knoten}, {(t * m + u) * m + v for t, u, v in kanten}, ab)
    assert (None if weg is None else len(weg) - 1) == erwartet
    if weg is not None:
        assert weg[0] == start and weg[-1] == ziel
        for t, (a, b) in enumerate(zip(weg, weg[1:])):
            assert b == a or b in karte.nach[a]
            assert (t + 1, b) not in knoten and (t, a, b) not in kanten and not (b in ab and t + 1 >= ab[b])


@pytest.mark.parametrize("seed", range(80))
def test_reihenfolgeplanung_gegen_schichtsuche(seed):
    """Jeder Weg ist der kürzeste um die (tatsächlich gewählten) Wege der vorigen; scheitert die Planung, findet auch die Schichtsuche nichts."""
    karte = karte_gitter(11, 7, 3, 5) if seed % 2 else karte_aus_bild(KARTEN["haken"])
    n = 8 if seed % 2 else 3
    starts, ziele = A.instanz(karte, n, seed)
    erg = A.reihenfolge(karte, starts, ziele)
    knoten, kanten, ab = set(), set(), {}
    ungeplant = set(starts)
    for i in range(n):
        ungeplant.discard(starts[i])
        erwartet = schichten(karte, starts[i], ziele[i], knoten | {(1, v) for v in ungeplant}, kanten, ab)
        weg = erg.wege[i]
        if weg is None:
            assert erwartet is None and erg.gescheitert == i and not erg.geloest
            return
        assert len(weg) - 1 == erwartet
        knoten |= {(t, v) for t, v in enumerate(weg[:-1])}
        kanten |= {(t, b, a) for t, (a, b) in enumerate(zip(weg, weg[1:])) if a != b}
        ab[weg[-1]] = len(weg) - 1
    assert erg.geloest and erg.kosten == sum(len(w) - 1 for w in erg.wege)
    pruefe(karte, starts, ziele, erg.wege)


@pytest.mark.parametrize("seed", range(60))
def test_zusammenstoesse_gegen_paarweises_nachzaehlen(seed):
    rng = random.Random(seed)
    karte = karte_aus_bild(KARTEN["offen"])
    wege = []
    for _ in range(rng.randrange(2, 5)):
        w = [rng.randrange(karte.m)]
        for _ in range(rng.randrange(0, 7)):
            w.append(rng.choice((w[-1], *karte.nach[w[-1]])))
        wege.append(w)
    lang = max(len(w) for w in wege)
    ort = lambda w, t: w[min(t, len(w) - 1)]
    alle = []
    for t in range(lang):
        for i, j in itertools.combinations(range(len(wege)), 2):
            if t >= max(len(wege[i]), len(wege[j])):
                continue                                  # beide sind angekommen: Ziele sind in echten Lösungen verschieden
            if ort(wege[i], t) == ort(wege[j], t):
                alle.append((t, 0, i, j))
            if ort(wege[i], t) != ort(wege[i], t + 1) and ort(wege[i], t) == ort(wege[j], t + 1) and ort(wege[i], t + 1) == ort(wege[j], t):
                alle.append((t, 1, i, j))
    zahl, erster = A.zusammenstoesse(wege)
    assert zahl == len(alle)
    if alle:
        t, art, i, j = min(alle)
        assert erster[:4] == ("feld" if art == 0 else "tausch", t, i, j)
    else:
        assert erster is None
