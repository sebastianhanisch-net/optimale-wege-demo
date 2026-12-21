"""Messreihe neu rechnen: data/messung.json.

    python tools/vorrechnen.py [--prozesse 3]          schreibt die Datei
    python tools/vorrechnen.py --check [--prozesse 3]  rechnet alles neu und vergleicht (Rückgabewert 1 bei Abweichung)
    --zwischen DATEI                                    Zwischenstand je Karte und Fahrzeugzahl; setzt nach einem Abbruch dort an

Je Karte und Fahrzeugzahl 200 Instanzen (Zufalls-Seeds 31300 bis 31499): CBS mit 10 000 Knoten, Reihenfolgeplanung (ein Durchgang),
Reihenfolgeplanung mit Umstellen (30 Durchgänge), PIBT (1000 Takte)."""

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import cbs_algorithm as A  # noqa: E402
import cbs_constants as C  # noqa: E402
import cbs_daten as D  # noqa: E402


def zeile(auftrag):
    name, n, seed = auftrag
    karte = C.karte(name)
    starts, ziele = A.instanz(karte, n, seed)
    cbs = A.cbs(karte, starts, ziele, budget=C.BUDGET_MESSUNG)
    if cbs.geloest:
        A.pruefe_loesung(karte, starts, ziele, cbs.wege)
    pp = A.reihenfolge(karte, starts, ziele)
    um = A.umstellen(karte, starts, ziele, C.UMSTELL_VERSUCHE)
    pibt = A.pibt_einmal(karte, starts, ziele, seed)
    for erg in (pp, um, pibt):
        if erg.geloest:
            A.pruefe_loesung(karte, starts, ziele, erg.wege)
    wert = lambda erg: erg.kosten if erg.geloest else -1
    return [seed, A.untere_schranke(karte, starts, ziele), wert(cbs), cbs.schranke, cbs.verzweigt, wert(pp), wert(um), wert(pibt)]


def rechnen(prozesse: int, zwischen: Path = None) -> dict:
    """`zwischen`: Datei für den Zwischenstand; ein abgebrochener Lauf setzt dort wieder an."""
    fertig = json.loads(zwischen.read_text(encoding="utf-8")) if zwischen and zwischen.exists() else {}
    daten = {"budget": C.BUDGET_MESSUNG, "spalten": list(D.SPALTEN), "faelle": {}}
    start = time.time()
    with Pool(prozesse) as pool:
        for name in (C.KARTE_LINIE, C.KARTE_KLEIN):
            daten["faelle"][name] = {}
            for n in C.N_MESSUNG:
                schluessel = "%s %d" % (name, n)
                if schluessel not in fertig:
                    fertig[schluessel] = pool.map(zeile, [(name, n, seed) for seed in C.MESS_SEEDS], chunksize=1)
                    if zwischen:
                        zwischen.write_text(json.dumps(fertig), encoding="utf-8")
                daten["faelle"][name][str(n)] = fertig[schluessel]
                print("%s N=%d fertig nach %.0f s" % (name, n, time.time() - start), flush=True)
    return daten


def text(daten: dict) -> str:
    """Kompakt und stabil: eine Zeile je Instanz."""
    teile = []
    for name, je_n in daten["faelle"].items():
        ns = ",\n".join('  "%s": [\n%s\n  ]' % (n, ",\n".join("   " + json.dumps(z, separators=(",", ":")) for z in zeilen))
                        for n, zeilen in je_n.items())
        teile.append(' "%s": {\n%s\n }' % (name, ns))
    return '{"budget": %d, "spalten": %s,\n"faelle": {\n%s\n}}\n' % (daten["budget"], json.dumps(daten["spalten"]), ",\n".join(teile))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--prozesse", type=int, default=3)
    ap.add_argument("--zwischen", type=Path, help="Datei für den Zwischenstand (Wiederaufnahme nach Abbruch)")
    args = ap.parse_args()
    daten = rechnen(args.prozesse, args.zwischen)
    if args.check:
        alt = json.loads(D.PFAD.read_text(encoding="utf-8"))
        fehler = pruefungen = 0
        for name, je_n in daten["faelle"].items():
            for n, zeilen in je_n.items():
                for neu, gespeichert in zip(zeilen, alt["faelle"][name][n]):
                    pruefungen += 1
                    if neu != gespeichert:
                        fehler += 1
                        print("Abweichung", name, n, neu, gespeichert)
        print("GESAMT: %d Prüfungen, %d Fehler" % (pruefungen, fehler))
        return 1 if fehler else 0
    D.PFAD.parent.mkdir(exist_ok=True)
    D.PFAD.write_text(text(daten), encoding="utf-8", newline="\n")
    print("geschrieben:", D.PFAD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
