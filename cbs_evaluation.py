"""Rechnung zu einer Einstellung, Zahlenformate und die Verdikte als reine Funktionen (Art, Text)."""

from dataclasses import dataclass

import cbs_algorithm as A
import cbs_constants as C


@dataclass
class Analyse:
    n: int
    karte: str
    seed: int
    starts: list
    ziele: list
    schranke_wege: int                  # Summe der kürzesten Wege
    cbs: A.CbsErgebnis
    reihenfolge: A.ReihenfolgeErgebnis
    umstellen: A.ReihenfolgeErgebnis
    pibt: A.PibtErgebnis


def analysiere(n: int, karte: str, seed: int, budget: int = C.BUDGET_LIVE) -> Analyse:
    k = C.karte(karte)
    starts, ziele = A.instanz(k, n, seed)
    return Analyse(n, karte, seed, starts, ziele, A.untere_schranke(k, starts, ziele),
                   A.cbs(k, starts, ziele, budget=budget, baum=C.BAUM_KNOTEN), A.reihenfolge(k, starts, ziele),
                   A.umstellen(k, starts, ziele, C.UMSTELL_VERSUCHE), A.pibt_einmal(k, starts, ziele, seed))


def ordnungen(n: int, karte: str, seed: int, anzahl: int = C.ZUFALLS_ORDNUNGEN) -> list:
    """Experiment 1: Summen (None = gescheitert) von `anzahl` zufälligen Reihenfolgen derselben Instanz."""
    k = C.karte(karte)
    starts, ziele = A.instanz(k, n, seed)
    return A.zufaellige_reihenfolgen(k, starts, ziele, anzahl, seed)


# ---------------------------------------------------------------- Formate
def zahl(x: float, stellen: int = 1) -> str:
    return ("%.*f" % (stellen, x)).replace(".", ",")


def tausend(x: int) -> str:
    return "{:,}".format(x).replace(",", ".")


def takte(x) -> str:
    return "kein Plan" if x is None else "%d Takte" % x


def anteil(teil: int, ganz: int) -> str:
    return "%d von %d" % (teil, ganz)


def knoten_dativ(x: int) -> str:
    """„nach 1 verzweigtem Knoten“, sonst „nach 40 verzweigten Knoten“."""
    return "%s %s Knoten" % (tausend(x), "verzweigtem" if x == 1 else "verzweigten")


# ---------------------------------------------------------------- Verdikte
def verdikt_instanz(n: int, optimum, schranke: int, verzweigt: int, reihenfolge, gescheitert, pibt, budget: int = C.BUDGET_LIVE) -> tuple:
    """Kernfrage für die eingestellte Instanz. optimum/reihenfolge/pibt: Summe der Ankunftstakte oder None; gescheitert: Nummer (ab 0) des
    Fahrzeugs ohne Weg."""
    if optimum is None:
        satz = ("CBS bricht hier nach **%s verzweigten Knoten** ohne Lösung ab. Bewiesen ist nur: Das Optimum liegt bei **mindestens %d Takten**."
                % (tausend(budget), schranke))
        if reihenfolge is not None:
            satz += " Die feste Reihenfolge hat in diesem Fall einen Plan mit %d Takten." % reihenfolge
        else:
            satz += " Auch die feste Reihenfolge findet hier keinen Plan."
        return "warning", satz
    if reihenfolge is None:
        return "warning", ("Die feste Reihenfolge findet **keinen Plan**: Fahrzeug %d hat keinen Weg mehr, der die vorigen (und im ersten Takt die "
                           "Startfelder der noch nicht geplanten) meidet. CBS findet nach %s die kleinste Summe, **%d Takte**."
                           % (gescheitert + 1, knoten_dativ(verzweigt), optimum))
    mehr = reihenfolge - optimum
    if mehr == 0:
        return "info", ("Hier kostet die feste Reihenfolge **nichts**: Sie und CBS kommen auf %d Takte (CBS: %s %s Knoten). Der Plan der "
                        "Reihenfolge ist damit hier nachweislich optimal."
                        % (optimum, tausend(verzweigt), "verzweigter" if verzweigt == 1 else "verzweigte"))
    return "success", ("Die feste Reihenfolge braucht **%d %s mehr** als nötig (%d statt %d, %s %%). CBS findet das Optimum nach %s."
                       % (mehr, "Takt" if mehr == 1 else "Takte", reihenfolge, optimum, zahl(100.0 * mehr / optimum), knoten_dativ(verzweigt)))


def verdikt_ordnungen(werte: list, optimum) -> tuple:
    """Experiment 1. werte: Summen oder None; optimum: Ergebnis von CBS oder None."""
    anzahl = len(werte)
    gut = [w for w in werte if w is not None]
    scheitern = anzahl - len(gut)
    if not gut:
        return "warning", "Von %d zufälligen Reihenfolgen findet **keine** einen Plan." % anzahl
    spanne = "Die gelungenen Pläne liegen zwischen %d und %d Takten." % (min(gut), max(gut))
    if optimum is None:
        return "info", ("Von %d zufälligen Reihenfolgen scheitern %d. %s Ob die beste davon optimal ist, bleibt offen, weil CBS hier abbricht."
                        % (anzahl, scheitern, spanne))
    treffer = sum(1 for w in gut if w == optimum)
    satz = "Von %d zufälligen Reihenfolgen scheitern %d, **%d erreichen das Optimum** von %d Takten. %s" % (anzahl, scheitern, treffer, optimum, spanne)
    if treffer == 0:
        return "warning", satz
    return ("info" if treffer * 2 >= anzahl else "success"), satz


def verdikt_suche(z: dict, budget: int = C.BUDGET_MESSUNG) -> tuple:
    """Experiment 2: Zeile aus cbs_daten.zusammenfassung."""
    satz = ("Mit %d Fahrzeugen löst CBS **%d von %d** Fällen innerhalb von %s verzweigten Knoten. Der Median liegt bei %s Knoten, das Mittel bei %s "
            "(ungelöste zählen mit %s); %d Fälle haben gar keinen Zusammenstoß."
            % (z["n"], z["geloest"], z["faelle"], tausend(budget), zahl(z["knoten_median"], 0 if z["knoten_median"] == int(z["knoten_median"]) else 1),
               zahl(z["knoten_mittel"], 0), tausend(budget), z["ohne_konflikt"]))
    satz += " Mit dem Knotenbudget der App (%s) wären es %d." % (tausend(C.BUDGET_LIVE), z["geloest_live"])
    if z["anteil_geloest"] >= 95.0:
        return "success", satz
    if z["anteil_geloest"] >= 50.0:
        return "info", satz
    return "warning", satz


def verdikt_preis(z: dict) -> tuple:
    """Experiment 3: Zeile aus cbs_daten.zusammenfassung."""
    r, p = z["reihenfolge"], z["pibt"]
    if not r["faelle"]:
        return "warning", "Für diese Fahrzeugzahl hat CBS keinen Fall gelöst; ein Vergleich mit dem Optimum ist nicht möglich."
    satz = ("Unter den %d Fällen, die CBS mit %d Fahrzeugen gelöst hat, scheitert die feste Reihenfolge in %d, und in %d weiteren liegt sie mehr als "
            "%s %% über dem Optimum." % (r["faelle"], z["n"], r["scheitert"], r["schlecht"] - r["scheitert"], zahl(C.SCHWELLE_SCHLECHT, 0)))
    if r["median"] is not None:
        satz += " Im Median der gelungenen liegt sie %s %% darüber" % zahl(r["median"])
        satz += ", PIBT %s %%." % zahl(p["median"]) if p["median"] is not None else "."
    return ("success" if r["anteil_schlecht"] >= 5.0 else "info"), satz
