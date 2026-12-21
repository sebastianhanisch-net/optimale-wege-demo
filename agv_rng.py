"""Zufallsquelle der AGV-Linie: SplitMix64, nur Ganzzahlen, auf jeder Plattform bitgleich.

Dieselbe Folge wie in der Vormessung (`vormessung.py`, Klasse `Zufall`), damit deren Läufe exakt nachrechenbar sind.
Teil des gemeinsamen Rechenkerns: unverändert in jede Demo der Linie kopieren."""

M64 = (1 << 64) - 1


class Zufall:
    """SplitMix64 mit den drei Zugriffen, die die Linie braucht."""

    def __init__(self, seed: int):
        self.s = seed & M64

    def u64(self) -> int:
        self.s = (self.s + 0x9E3779B97F4A7C15) & M64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def ganz(self, n: int) -> int:
        """Ganze Zahl in 0 .. n-1 (Modulo; die Verzerrung ist bei den hier vorkommenden n ohne Belang)."""
        return self.u64() % n

    def mischen(self, liste: list) -> list:
        """Fisher-Yates an Ort und Stelle; gibt dieselbe Liste zurück."""
        for i in range(len(liste) - 1, 0, -1):
            j = self.ganz(i + 1)
            liste[i], liste[j] = liste[j], liste[i]
        return liste
