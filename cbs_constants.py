"""Konstanten: Regler-Grenzen, feste Annahmen, Karten, Farben und Presets."""

from functools import lru_cache

from agv_karte import karte_gitter, standard_karte

N_MIN, N_MAX, DEFAULT_N = 2, 12, 8
SEED_MAX, DEFAULT_SEED = 999999, 31301

KARTE_LINIE, KARTE_KLEIN = "linie", "klein"
KARTEN_NAMEN = {KARTE_LINIE: "Fläche der Linie (26 × 16, 216 Felder)", KARTE_KLEIN: "Kleine Fläche (11 × 7, 45 Felder)"}
DEFAULT_KARTE = KARTE_LINIE

BUDGET_LIVE = 1500              # verzweigte Knoten je Klick in der App
BUDGET_MESSUNG = 10000          # verzweigte Knoten in der vorgerechneten Messreihe
BAUM_KNOTEN = 31                # so viele Knoten des Konfliktbaums werden höchstens gezeichnet (dazu der Lösungsweg)
UMSTELL_VERSUCHE = 30
ZUFALLS_ORDNUNGEN = 100         # Experiment 1

N_MESSUNG = tuple(range(N_MIN, N_MAX + 1))
MESS_SEEDS = tuple(range(31300, 31500))
SCHWELLE_SCHLECHT = 10.0        # mehr als so viel Prozent über dem Optimum zählt als schlecht

COLOR_CBS = "#0072B2"
COLOR_REIHENFOLGE = "#E69F00"
COLOR_UMSTELLEN = "#009E73"
COLOR_PIBT = "#CC79A7"
COLOR_GRAU = "rgba(128,128,128,0.55)"


@lru_cache(maxsize=None)
def karte(name: str):
    """Die beiden Karten: die Fläche der Linie und ein kleiner Ausschnitt mit demselben Gangraster."""
    if name == KARTE_LINIE:
        return standard_karte()
    if name == KARTE_KLEIN:
        return karte_gitter(11, 7, 3, 5, name="klein")
    raise ValueError("unbekannte Karte: %r" % name)


# Bewusst ausgesuchte Fälle (Seeds ab 31300 durchgesehen), damit je ein Verhalten zu sehen ist; wie häufig es ist, zeigt die Messreihe.
PRESETS = {
    "Standard: Reihenfolge kostet Takte": {"n": DEFAULT_N, "karte": DEFAULT_KARTE, "seed": DEFAULT_SEED},
    "Reihenfolge findet keinen Plan": {"n": 6, "karte": KARTE_KLEIN, "seed": 31300},
    "Eng: großer Unterschied": {"n": 6, "karte": KARTE_KLEIN, "seed": 31304},
    "Kein Unterschied": {"n": 8, "karte": KARTE_LINIE, "seed": 31316},
    "Zu schwer für das Budget": {"n": 12, "karte": KARTE_LINIE, "seed": 31307},
}
PRESET_HELP = {
    "Standard: Reihenfolge kostet Takte": "Acht Fahrzeuge auf der Fläche der Linie: Alle Verfahren haben einen Plan, die feste Reihenfolge ist länger als das Optimum.",
    "Reihenfolge findet keinen Plan": "Sechs Fahrzeuge auf der kleinen Fläche: Ein Fahrzeug kommt in der festen Reihenfolge nicht mehr durch, CBS findet einen Plan.",
    "Eng: großer Unterschied": "Sechs Fahrzeuge auf der kleinen Fläche: Die feste Reihenfolge braucht viel länger als das Optimum.",
    "Kein Unterschied": "Acht Fahrzeuge, CBS muss nur einmal verzweigen: Die feste Reihenfolge ist hier schon optimal.",
    "Zu schwer für das Budget": "Zwölf Fahrzeuge: CBS bricht nach dem Knotenbudget ab und kennt nur eine untere Schranke.",
}
