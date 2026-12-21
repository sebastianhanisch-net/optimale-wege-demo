"""Plotly-Figuren. Alle Achsen fest (kein Zoomen beim Scrollen auf dem Telefon)."""

import plotly.graph_objects as go

import cbs_constants as C


def _fest(fig, hoehe: int):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=30, b=10), dragmode=False,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig


# ---------------------------------------------------------------- Konfliktbaum
def verbot_text(karte, verbot) -> str:
    """Ein Verbot in Klarschrift; Felder als (Spalte, Zeile), ab 1 gezählt."""
    ort = lambda v: "(%d, %d)" % (karte.zellen[v][0] + 1, karte.zellen[v][1] + 1)
    if verbot is None:
        return "Wurzel: jeder nimmt seinen kürzesten Weg"
    if verbot[0] == "feld":
        _, i, t, v = verbot
        return "Fahrzeug %d darf in Takt %d nicht auf Feld %s" % (i + 1, t, ort(v))
    _, i, t, u, v = verbot
    return "Fahrzeug %d darf in Takt %d nicht von %s nach %s" % (i + 1, t + 1, ort(u), ort(v))


def baum_orte(zeilen: list) -> dict:
    """{Knotennummer: (x, y)}: Blätter nebeneinander, jeder Elternknoten mittig über seinen gezeichneten Kindern, y = -Tiefe."""
    kinder, tiefe = {}, {}
    for z in zeilen:                                     # Eltern haben immer die kleinere Nummer
        kinder[z["nr"]] = []
        tiefe[z["nr"]] = 0 if z["eltern"] is None else tiefe[z["eltern"]] + 1
        if z["eltern"] is not None:
            kinder[z["eltern"]].append(z["nr"])
    x, naechstes = {}, 0
    stapel = [(zeilen[0]["nr"], False)]
    while stapel:
        nr, fertig = stapel.pop()
        if fertig:
            x[nr] = sum(x[k] for k in kinder[nr]) / len(kinder[nr])
        elif not kinder[nr]:
            x[nr] = naechstes
            naechstes += 1
        else:
            stapel.append((nr, True))
            stapel.extend((k, False) for k in reversed(kinder[nr]))
    return {nr: (x[nr], -tiefe[nr]) for nr in x}


def weg_zur_loesung(zeilen: list, loesung) -> set:
    je = {z["nr"]: z for z in zeilen}
    aus = set()
    nr = loesung
    while nr is not None:
        aus.add(nr)
        nr = je[nr]["eltern"]
    return aus


def build_baum(karte, zeilen: list, loesung):
    orte = baum_orte(zeilen)
    weg = weg_zur_loesung(zeilen, loesung) if loesung is not None else set()
    fig = go.Figure()
    for auf_dem_weg, farbe, breite in ((False, C.COLOR_GRAU, 1), (True, C.COLOR_CBS, 3)):
        xs, ys = [], []
        for z in zeilen:
            if z["eltern"] is None or (z["nr"] in weg) != auf_dem_weg:
                continue
            a, b = orte[z["eltern"]], orte[z["nr"]]
            xs += [a[0], b[0], None]
            ys += [a[1], b[1], None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=farbe, width=breite), hoverinfo="skip", showlegend=False))
    gruppen = (
        ("Lösung", lambda z: z["nr"] == loesung, C.COLOR_UMSTELLEN, "star", 18),
        ("verzweigt", lambda z: z["nr"] != loesung and z["verzweigt"] is not None, C.COLOR_CBS, "circle", 12),
        ("noch offen", lambda z: z["nr"] != loesung and z["verzweigt"] is None, C.COLOR_GRAU, "circle-open", 11),
    )
    for name, filt, farbe, form, groesse in gruppen:
        teil = [z for z in zeilen if filt(z)]
        if not teil:
            continue
        texte = ["%s<br>Summe %d Takte, %d Zusammenstöße%s" % (verbot_text(karte, z["verbot"]), z["kosten"], z["stoesse"],
                 "" if z["verzweigt"] is None else "<br>als %d. Knoten verzweigt" % z["verzweigt"]) for z in teil]
        beschriftung = [str(z["kosten"]) for z in teil] if len(zeilen) <= 40 else None
        fig.add_trace(go.Scatter(x=[orte[z["nr"]][0] for z in teil], y=[orte[z["nr"]][1] for z in teil],
                                 mode="markers+text" if beschriftung else "markers", text=beschriftung, textposition="top center",
                                 marker=dict(color=farbe, symbol=form, size=groesse, line=dict(width=2, color=farbe)),
                                 hovertext=texte, hoverinfo="text", name=name))
    tiefe = -min(y for _, y in orte.values())
    fig.update_xaxes(visible=False)
    fig.update_yaxes(title="Tiefe (Zahl der Verbote)", showgrid=False, zeroline=False, tickvals=list(range(0, -tiefe - 1, -max(1, tiefe // 8))),
                     ticktext=[str(-v) for v in range(0, -tiefe - 1, -max(1, tiefe // 8))], range=[-tiefe - 0.6, 0.8])
    return _fest(fig, min(620, 200 + 40 * tiefe))


# ---------------------------------------------------------------- Experiment 1
def build_ordnungen(werte: list, optimum):
    gut = sorted(w for w in werte if w is not None)
    schluessel = sorted(set(gut))
    x = ["%d" % s for s in schluessel]
    y = [gut.count(s) for s in schluessel]
    farben = [C.COLOR_UMSTELLEN if s == optimum else C.COLOR_REIHENFOLGE for s in schluessel]
    if len(gut) < len(werte):
        x.append("kein Plan")
        y.append(len(werte) - len(gut))
        farben.append(C.COLOR_PIBT)
    fig = go.Figure(go.Bar(x=x, y=y, marker_color=farben, text=y, textposition="outside",
                           hovertemplate="%{x} Takte: %{y} Reihenfolgen<extra></extra>"))
    fig.update_xaxes(title="Summe der Ankunftstakte", type="category")
    fig.update_yaxes(title="Reihenfolgen", range=[0, max(y) * 1.18])
    fig.update_layout(showlegend=False)
    return _fest(fig, 320)


# ---------------------------------------------------------------- Experiment 2
def build_geloest(reihen: dict, n: int, karte: str):
    fig = go.Figure()
    for name, reihe in reihen.items():
        gewaehlt = name == karte
        fig.add_trace(go.Scatter(x=[z["n"] for z in reihe], y=[z["anteil_geloest"] for z in reihe], mode="lines+markers",
                                 name=C.KARTEN_NAMEN[name], line=dict(color=C.COLOR_CBS if name == C.KARTE_LINIE else C.COLOR_REIHENFOLGE,
                                 width=3 if gewaehlt else 1.5, dash="solid" if gewaehlt else "dot"),
                                 hovertemplate="%{x} Fahrzeuge: %{y:.1f} % gelöst<extra></extra>"))
    fig.add_vline(x=n, line_width=1, line_dash="dash", line_color=C.COLOR_GRAU)
    fig.update_xaxes(title="Fahrzeuge", dtick=1)
    fig.update_yaxes(title="von CBS gelöste Fälle (%)", range=[0, 105])
    return _fest(fig, 320)


def build_knoten(reihe: tuple, n: int):
    """Verzweigte Knoten je Fahrzeugzahl auf einer Karte; logarithmisch, deshalb überall plus 1."""
    fig = go.Figure()
    for schluessel, name, farbe, strich in (("knoten_median", "Median", C.COLOR_CBS, "solid"), ("knoten_mittel", "Mittel", C.COLOR_REIHENFOLGE, "solid"),
                                            ("knoten_p90", "90 % der Fälle höchstens", C.COLOR_PIBT, "dot")):
        fig.add_trace(go.Scatter(x=[z["n"] for z in reihe], y=[z[schluessel] + 1 for z in reihe], mode="lines+markers", name=name,
                                 line=dict(color=farbe, dash=strich), customdata=[z[schluessel] for z in reihe],
                                 hovertemplate="%{x} Fahrzeuge: %{customdata:.1f} Knoten<extra></extra>"))
    fig.add_vline(x=n, line_width=1, line_dash="dash", line_color=C.COLOR_GRAU)
    fig.update_xaxes(title="Fahrzeuge", dtick=1)
    fig.update_yaxes(title="verzweigte Knoten + 1 (log.)", type="log")
    return _fest(fig, 320)


# ---------------------------------------------------------------- Experiment 3
def build_preis(reihe: tuple, n: int):
    """Anteil der von CBS gelösten Fälle, in denen ein Verfahren scheitert oder mehr als die Schwelle über dem Optimum liegt."""
    fig = go.Figure()
    for schluessel, name, farbe in (("reihenfolge", "Feste Reihenfolge", C.COLOR_REIHENFOLGE), ("umstellen", "mit Umstellen", C.COLOR_UMSTELLEN),
                                    ("pibt", "PIBT", C.COLOR_PIBT)):
        fig.add_trace(go.Scatter(x=[z["n"] for z in reihe], y=[z[schluessel]["anteil_schlecht"] for z in reihe], mode="lines+markers", name=name,
                                 line=dict(color=farbe), customdata=[[z[schluessel]["schlecht"], z[schluessel]["faelle"]] for z in reihe],
                                 hovertemplate="%{x} Fahrzeuge: %{customdata[0]} von %{customdata[1]} Fällen<extra></extra>"))
    fig.add_vline(x=n, line_width=1, line_dash="dash", line_color=C.COLOR_GRAU)
    fig.update_xaxes(title="Fahrzeuge", dtick=1)
    fig.update_yaxes(title="kein Plan oder > %d %% darüber (%%)" % C.SCHWELLE_SCHLECHT, rangemode="tozero")
    return _fest(fig, 340)
