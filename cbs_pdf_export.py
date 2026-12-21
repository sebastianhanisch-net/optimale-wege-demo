"""PDF-Zusammenfassung der eingestellten Instanz (fpdf2, Standardschrift: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import cbs_constants as C
import cbs_evaluation as ev

_ERSATZ = {"–": "-", "—": "-", "„": '"', "“": '"', "‚": "'", "‘": "'", "…": "...", "≥": ">=", "≤": "<=", "×": "x"}


def latin1(text: str) -> str:
    """Zeichen ersetzen, die die Standardschrift nicht kennt; Fettdruck-Sternchen entfernen."""
    for alt, neu in _ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def zeilen(a) -> list:
    """Tabellenzeilen (Verfahren, Summe der Ankunftstakte, Bemerkung)."""
    cbs = a.cbs
    return [
        ("Summe der kürzesten Wege (Schranke)", ev.takte(a.schranke_wege), "ohne Rücksicht auf die anderen"),
        ("CBS (optimal)" if cbs.geloest else "CBS (abgebrochen)", ev.takte(cbs.kosten) if cbs.geloest else "mindestens %d Takte" % cbs.schranke,
         "%s Knoten verzweigt" % ev.tausend(cbs.verzweigt)),
        ("Feste Reihenfolge 1 bis %d" % a.n, ev.takte(a.reihenfolge.kosten),
         "" if a.reihenfolge.geloest else "kein Weg für Fahrzeug %d" % (a.reihenfolge.gescheitert + 1)),
        ("Reihenfolge mit Umstellen", ev.takte(a.umstellen.kosten), "%d Durchgänge" % a.umstellen.versuche),
        ("PIBT", ev.takte(a.pibt.kosten), "" if a.pibt.geloest else "nach %d Takten nicht alle am Ziel" % a.pibt.takte),
    ]


def build_pdf(a, verdikt: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, latin1("Optimal mit Conflict-Based Search"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1("%s, %d Fahrzeuge, Zufalls-Seed %d, höchstens %s verzweigte Knoten. Ausgedachtes Modell, keine Betriebsdaten."
                                % (C.KARTEN_NAMEN[a.karte], a.n, a.seed, ev.tausend(C.BUDGET_LIVE))), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    breiten = (70, 45, 70)
    pdf.set_font("Helvetica", "B", 10)
    for text, breite in zip(("Verfahren", "Summe der Ankunft", "Bemerkung"), breiten):
        pdf.cell(breite, 7, latin1(text), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for reihe in zeilen(a):
        for text, breite in zip(reihe, breiten):
            pdf.cell(breite, 7, latin1(text), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.multi_cell(0, 6, latin1(verdikt), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
