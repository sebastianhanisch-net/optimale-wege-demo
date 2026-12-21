"""Die Fläche der AGV-Linie: Gitter mit Gängen, Verkehrsordnung und Entfernungen.

Eine `Karte` ist nur: befahrbare Felder (Koordinaten, feste Nummerierung), je Feld die erlaubten Nachbarn (Reihenfolge rechts, links, unten, oben;
y wächst nach unten) und die daraus folgenden Entfernungen. Jede Karte ist stark zusammenhängend (sonst ValueError).

Standardfläche (26 x 16, Gänge 1 breit, 216 Felder), zweite Karte (25 x 13, 136 Felder) und zweispurige Fläche (32 x 22, 504 Felder) sind
Feld für Feld dieselben wie in der Vormessung. Teil des gemeinsamen Rechenkerns: unverändert kopieren."""

from collections import deque
from functools import lru_cache

RICHTUNGEN = ((1, 0), (-1, 0), (0, 1), (0, -1))
ORDNUNGEN = ("frei", "einbahn", "rechts")
MUSTER = ("beide", "zeilen", "spalten")
UNERREICHBAR = 10**6


class Karte:
    """Befahrbare Felder `zellen` (Liste von (x, y)) mit Nachfolgern `nach` (Liste von Feldnummern je Feld) in einem Rahmen b x h."""

    def __init__(self, b: int, h: int, zellen, nach, name: str = ""):
        self.b, self.h, self.name = b, h, name
        self.zellen = tuple((int(x), int(y)) for x, y in zellen)
        self.nach = tuple(tuple(int(c) for c in n) for n in nach)
        if len(self.zellen) != len(self.nach) or len(set(self.zellen)) != len(self.zellen):
            raise ValueError("Felder und Nachfolger passen nicht zusammen")
        self.nr = {p: k for k, p in enumerate(self.zellen)}
        rueck = [[] for _ in self.zellen]
        for a, n in enumerate(self.nach):
            for c in n:
                rueck[c].append(a)
        self.rueck = tuple(tuple(n) for n in rueck)
        self._d = {}
        if self.zellen and (len(_erreichbar(self.nach, 0)) < self.m or len(_erreichbar(self.rueck, 0)) < self.m):
            raise ValueError("Karte nicht stark zusammenhängend: " + (name or "ohne Namen"))

    @property
    def m(self) -> int:
        """Zahl der befahrbaren Felder."""
        return len(self.zellen)

    def zelle(self, x: int, y: int) -> int:
        return self.nr[(x, y)]

    def dist(self, ziel: int) -> list:
        """dist(ziel)[feld] = Schrittzahl vom Feld zum Ziel entlang der erlaubten Richtungen (Rückwärtssuche, je Ziel einmal)."""
        d = self._d.get(ziel)
        if d is None:
            d = [UNERREICHBAR] * self.m
            d[ziel] = 0
            q = deque([ziel])
            while q:
                b = q.popleft()
                for a in self.rueck[b]:
                    if d[a] > d[b] + 1:
                        d[a] = d[b] + 1
                        q.append(a)
            self._d[ziel] = d
        return d

    def mittlerer_weg(self) -> float:
        """Mittlere Schrittzahl über alle geordneten Paare verschiedener Felder."""
        summe = sum(sum(self.dist(z)) for z in range(self.m))
        return summe / (self.m * (self.m - 1))

    def einbahnkanten(self) -> list:
        """Alle (von, nach), die nur in dieser Richtung befahrbar sind."""
        return [(a, c) for a in range(self.m) for c in self.nach[a] if a not in self.nach[c]]


def _erreichbar(nach, start):
    gesehen = {start}
    q = deque([start])
    while q:
        a = q.popleft()
        for c in nach[a]:
            if c not in gesehen:
                gesehen.add(c)
                q.append(c)
    return gesehen


def karte_aus_regel(b: int, h: int, frei, erlaubt=None, name: str = "") -> Karte:
    """Karte aus einer Menge befahrbarer Felder und einer Regel erlaubt(x, y, dx, dy) -> bool (ohne Regel: alles erlaubt)."""
    menge = set(frei)
    zellen = [(x, y) for y in range(h) for x in range(b) if (x, y) in menge]
    nr = {p: k for k, p in enumerate(zellen)}
    nach = [[nr[(x + dx, y + dy)] for dx, dy in RICHTUNGEN if (x + dx, y + dy) in nr and (erlaubt is None or erlaubt(x, y, dx, dy))] for x, y in zellen]
    return Karte(b, h, zellen, nach, name)


def karte_aus_bild(zeilen, name: str = "") -> Karte:
    """Karte aus Textzeilen: '#' ist gesperrt, jedes andere Zeichen befahrbar (in beide Richtungen). Für Handfälle und Tests."""
    h, b = len(zeilen), max(len(z) for z in zeilen)
    return karte_aus_regel(b, h, [(x, y) for y, z in enumerate(zeilen) for x, c in enumerate(z) if c != "#"], None, name)


def _regel(breite, dz, ds, ordnung, muster):
    """Die Verkehrsordnung als Regel erlaubt(x, y, dx, dy); None = keine Einschränkung."""
    if ordnung == "frei":
        return None
    zeilen_einbahn = muster in ("beide", "zeilen")
    spalten_einbahn = muster in ("beide", "spalten")

    if breite == 1:                                       # einspurig: Gang i*dz nach rechts (i gerade) bzw. links, Spalte j*ds nach oben (j gerade) bzw. unten
        def einspurig(x, y, dx, dy):
            if dy == 0:
                return not zeilen_einbahn or dx == (1 if (y // dz) % 2 == 0 else -1)
            return not spalten_einbahn or dy == (-1 if (x // ds) % 2 == 0 else 1)

        return einspurig

    def rechts(x, y, dx, dy):                             # je Gang eine Spur je Richtung; Kreuzungen werden Kreisverkehre
        zeile, spalte = y % dz < 2, x % ds < 2
        if dy == 0:
            return zeile and dx == (-1 if y % dz == 0 else 1)
        return spalte and dy == (1 if x % ds == 0 else -1)

    def einbahn(x, y, dx, dy):                            # beide Spuren eines Gangs gleich gerichtet, Gänge abwechselnd; Spurwechsel in beide Seiten
        zeile, spalte = y % dz < 2, x % ds < 2
        if dy == 0:
            if zeile:
                return not zeilen_einbahn or dx == (1 if (y // dz) % 2 == 0 else -1)
            return True
        if spalte:
            if zeile and dy == (1 if y % dz == 0 else -1):
                return True
            return not spalten_einbahn or dy == (-1 if (x // ds) % 2 == 0 else 1)
        return True

    return rechts if ordnung == "rechts" else einbahn


def karte_gitter(b: int, h: int, dz: int, ds: int, breite: int = 1, ordnung: str = "frei", muster: str = "beide", sackgassen: bool = False,
                 name: str = "") -> Karte:
    """Gänge: Zeilen mit y % dz < breite und Spalten mit x % ds < breite; dazwischen Regalblöcke.

    ordnung 'frei' | 'einbahn' | 'rechts' (Rechtsverkehr nur bei breite 2). muster (nur Einbahn): 'beide', 'zeilen', 'spalten'.
    sackgassen (nur breite 1, frei): jeder zweite Abschnitt der inneren Zeilengänge wird an einer Stelle zugestellt, die Reststücke enden blind."""
    if breite not in (1, 2) or dz <= breite or ds <= breite:
        raise ValueError("Gangbreite 1 oder 2, Gangraster größer als die Breite")
    if ordnung not in ORDNUNGEN or muster not in MUSTER:
        raise ValueError("unbekannte Verkehrsordnung oder unbekanntes Muster")
    if ordnung == "rechts" and breite != 2:
        raise ValueError("Rechtsverkehr braucht zwei Spuren (breite=2)")
    if sackgassen and (breite != 1 or ordnung != "frei" or ds < 4):
        raise ValueError("Sackgassen gibt es nur bei breite 1, ordnung 'frei' und Spaltenraster ab 4")
    frei = [(x, y) for y in range(h) for x in range(b) if y % dz < breite or x % ds < breite]
    if sackgassen:
        letzte = (h - 1) // dz
        schnitt = 1 + (ds - 1) // 2
        frei = [(x, y) for x, y in frei
                if not (y % dz == 0 and 0 < y // dz < letzte and x % ds == schnitt and (y // dz + x // ds) % 2 == 0)]
    return karte_aus_regel(b, h, frei, _regel(breite, dz, ds, ordnung, muster), name)


@lru_cache(maxsize=None)
def standard_karte(ordnung: str = "frei", sackgassen: bool = False) -> Karte:
    """Die Fläche der Linie: 26 x 16, Gänge 1 breit in den Zeilen 0, 3, ..., 15 und Spalten 0, 5, ..., 25; 216 Felder."""
    return karte_gitter(26, 16, 3, 5, 1, ordnung, sackgassen=sackgassen, name="standard")


@lru_cache(maxsize=None)
def zweite_karte(ordnung: str = "frei") -> Karte:
    """Längere Gänge: 25 x 13, Zeilen 0, 4, 8, 12 und Spalten 0, 8, 16, 24; 136 Felder."""
    return karte_gitter(25, 13, 4, 8, 1, ordnung, name="zweite")


@lru_cache(maxsize=None)
def zweispur_karte(ordnung: str = "frei") -> Karte:
    """Dieselben Regalblöcke mit 2 Felder breiten Gängen: 32 x 22, 504 Felder."""
    return karte_gitter(32, 22, 4, 6, 2, ordnung, name="zweispur")
