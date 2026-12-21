"""Optimal mit Conflict-Based Search - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück der Linie „Viele Fahrzeuge, eine Fläche“: N Fahrzeuge fahren einmal von ihrem Start zu ihrem Ziel. Conflict-Based Search plant zuerst jeden für
sich und verzweigt dann an den Zusammenstößen; das Ergebnis hat die kleinste Summe der Ankunftstakte. Verglichen mit der festen Reihenfolge und mit PIBT.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import cbs_algorithm as A
import cbs_constants as C
import cbs_daten as D
import cbs_evaluation as ev
import cbs_szene as S
from agv_szene import seite
from cbs_layout import dunkles_design, kopf_css
from cbs_pdf_export import build_pdf
from cbs_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from cbs_visualization import build_baum, build_geloest, build_knoten, build_ordnungen, build_preis, verbot_text

st.set_page_config(page_title="Optimal mit Conflict-Based Search – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="CBS sucht im Konfliktbaum ...", max_entries=48)
def _analyse(n, karte, seed):
    return ev.analysiere(n, karte, seed)


@st.cache_data(show_spinner="Zufällige Reihenfolgen werden durchprobiert ...", max_entries=48)
def _ordnungen(n, karte, seed):
    return ev.ordnungen(n, karte, seed)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in cbs_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🌳 Optimal mit Conflict-Based Search")
st.markdown(
    """
Mehrere Fahrzeuge sollen in **schmalen Gängen** jeweils von ihrem Start zu ihrem Ziel, ohne sich zu behindern. Eine einfache Antwort plant sie **in fester
Reihenfolge** nacheinander. **Conflict-Based Search (CBS)** findet dagegen den Plan mit der **kleinsten Summe der Ankunftstakte**, solange sein
Knotenbudget reicht: Es plant jeden für sich und löst Zusammenstöße durch Verzweigen. Die Demo zeigt, was die feste Reihenfolge an Takten kostet und wie teuer es ist, das Optimum zu beweisen.

Weiter unten: der **🌳 Konfliktbaum**, drei **🔬 Experimente**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert Conflict-Based Search", expanded=True):
    st.markdown(
        """
1. **Die Aufgabe** ist einmalig: Jedes Fahrzeug hat einen Start und ein Ziel. Ein Takt ist ein Feld, zwei Fahrzeuge stehen nie auf demselben Feld und
   tauschen nie die Plätze. Wer angekommen ist, bleibt stehen und versperrt das Feld (bei CBS und fester Reihenfolge; PIBT darf angekommene Fahrzeuge
   noch einmal wegschieben).
2. **Jeder für sich:** CBS berechnet zuerst jeden kürzesten Weg, ohne die anderen zu beachten.
3. **Zusammenstoß finden:** Stoßen Fahrzeug A und B zuerst in Takt t zusammen, muss in jedem gültigen Plan wenigstens einer von beiden dort ausweichen.
4. **Verzweigen:** CBS legt zwei Fälle an, „A darf das nicht“ und „B darf das nicht“, und plant nur das betroffene Fahrzeug neu.
5. **Bestensuche:** Immer wird der Fall mit der kleinsten Summe weiter verzweigt. Der erste Fall ohne Zusammenstoß ist deshalb optimal.
6. **Feste Reihenfolge** zum Vergleich: Fahrzeug 1 plant zuerst, Fahrzeug 2 um dessen Weg herum und so weiter; im ersten Takt fährt keines auf das Startfeld
   eines noch nicht geplanten. Schnell, aber weder immer optimal noch immer erfolgreich.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    n = st.slider("Fahrzeuge", *bounds("n_slider"), key="n_slider", help="Wie viele Fahrzeuge zugleich ihren Weg suchen.")
    karte_name = st.radio("Karte", list(C.KARTEN_NAMEN), format_func=C.KARTEN_NAMEN.get, key="karte_select",
                          help="Die Fläche der Linie oder ein kleiner Ausschnitt mit demselben Gangraster, auf dem es eng wird.")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1, help="Legt Starts und Ziele fest.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

sync_query_params({"n_slider": int(n), "karte_select": karte_name, "seed_input": int(seed)})

n, seed = int(n), int(seed)
karte = C.karte(karte_name)
a = _analyse(n, karte_name, seed)
cbs = a.cbs
optimum = cbs.kosten if cbs.geloest else None

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")


def _delta(kosten):
    if kosten is None or optimum is None:
        return None
    return "0" if kosten == optimum else "%+d gegen CBS" % (kosten - optimum)


m1, m2, m3, m4 = st.columns(4)
m1.metric("CBS: Summe der Ankunft", ev.takte(optimum) if optimum is not None else "≥ %d Takte" % cbs.schranke,
          delta="optimal" if optimum is not None else "abgebrochen", delta_color="off", delta_arrow="off")
m2.metric("Feste Reihenfolge", ev.takte(a.reihenfolge.kosten), delta=_delta(a.reihenfolge.kosten), delta_color="inverse")
m3.metric("PIBT", ev.takte(a.pibt.kosten), delta=_delta(a.pibt.kosten), delta_color="inverse")
m4.metric("Verzweigte Knoten", ev.tausend(cbs.verzweigt), delta="höchstens %s" % ev.tausend(C.BUDGET_LIVE), delta_color="off", delta_arrow="off")
st.caption("Summe der Ankunftstakte: für jedes Fahrzeug der Takt, ab dem es am Ziel bleibt, zusammengezählt. Ohne Rücksicht aufeinander wären es "
           "%d Takte (Summe der kürzesten Wege). PIBT entscheidet jeden Takt neu (siehe takt-vorrang-demo); „kein Plan“ heißt dort: nach %d Takten "
           "standen nicht alle zugleich am Ziel." % (a.schranke_wege, A.PIBT_TAKTE))

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

links = S.waehle_links(a)
if not a.reihenfolge.geloest:
    st.warning("Die feste Reihenfolge findet hier keinen Plan (Fahrzeug %d kommt nicht mehr durch).%s"
               % (a.reihenfolge.gescheitert + 1, " Die Draufsicht zeigt an ihrer Stelle: %s." % links[0] if links else ""))
plaene = []
if links:
    plaene.append((links[0], "Summe der Ankunft: %d Takte" % links[2], links[1]))
if cbs.geloest:
    plaene.append(("CBS, optimal", "Summe der Ankunft: %d Takte" % optimum, cbs.wege))
if plaene:
    st.iframe(seite(S.felder(karte, a.ziele, plaene), dunkles_design()), height="content")
    st.caption(("Beide Felder haben dieselben Starts und Ziele. " if len(plaene) == 2 else "")
               + "Die Linien sind die ganzen Wege; ein Tipp auf ein Fahrzeug hebt seinen Weg hervor. Eine Raute steht für „angekommen, ohne Auftrag“. "
               "Der Zähler „stehen 10 Takte oder länger“ zählt auch die Angekommenen.")
else:
    st.info("Für diese Instanz hat kein Verfahren innerhalb seiner Grenzen einen Plan gefunden; deshalb gibt es keine Draufsicht.")

kern = ev.verdikt_instanz(n, optimum, cbs.schranke, cbs.verzweigt, a.reihenfolge.kosten, a.reihenfolge.gescheitert, a.pibt.kosten)
st.download_button(
    "📄 Ergebnis als PDF", data=lambda: build_pdf(a, kern[1]), file_name="optimale-wege.pdf", mime="application/pdf", key="pdf_button",
    on_click="ignore",
)

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was kostet die feste Reihenfolge?")
getattr(st, kern[0])(kern[1])

st.markdown("---")

# --- Konfliktbaum --------------------------------------------------------------------------------------------------------------------------

st.subheader("🌳 Der Konfliktbaum")
if cbs.erzeugt == 1:
    st.info("Die kürzesten Wege stoßen hier nirgends zusammen: Der Baum besteht nur aus der Wurzel, und der erste Plan ist schon optimal.")
else:
    st.caption("Jeder Punkt ist ein Fall mit seinen Verboten; sein Wert ist die Summe der Ankunftstakte. Gezeigt werden höchstens die ersten %d "
               "erzeugten Fälle%s; insgesamt sind es %s." % (C.BAUM_KNOTEN, " und dazu der Weg zur Lösung" if cbs.geloest else "", ev.tausend(cbs.erzeugt)))
    st.plotly_chart(build_baum(karte, cbs.baum, cbs.loesung), width="stretch", key="baum_chart")
    erste = [z for z in cbs.baum if z["eltern"] == 0]
    if erste:
        st.markdown("**Die erste Verzweigung:** " + " **oder** ".join(verbot_text(karte, z["verbot"]) + " (Summe dann %d)" % z["kosten"] for z in erste)
                    + ". Felder als (Spalte, Zeile), von links oben ab 1 gezählt.")

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Liegt es nur an der Reihenfolge?")
st.caption("Dieselbe Instanz, %d zufällig gemischte Reihenfolgen, je ein Durchgang. Grün: trifft das Optimum." % C.ZUFALLS_ORDNUNGEN)
werte = _ordnungen(n, karte_name, seed)
st.plotly_chart(build_ordnungen(werte, optimum), width="stretch", key="ordnungen_chart")
kind, text = ev.verdikt_ordnungen(werte, optimum)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 2: Wie teuer ist Optimalität?")
st.caption("Vorgerechnet: je Fahrzeugzahl %d Instanzen (Zufalls-Seeds %d bis %d), höchstens %s verzweigte Knoten je Instanz. Die gestrichelte Linie "
           "steht bei Ihrer Fahrzeugzahl." % (len(C.MESS_SEEDS), C.MESS_SEEDS[0], C.MESS_SEEDS[-1], ev.tausend(C.BUDGET_MESSUNG)))
reihen = {name: D.reihe(name) for name in C.KARTEN_NAMEN}
links_sp, rechts_sp = st.columns(2)
links_sp.plotly_chart(build_geloest(reihen, n, karte_name), width="stretch", key="geloest_chart")
rechts_sp.plotly_chart(build_knoten(reihen[karte_name], n), width="stretch", key="knoten_chart")
zeile = D.zusammenfassung(karte_name, n)
kind, text = ev.verdikt_suche(zeile)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 3: Wie oft ist die feste Reihenfolge deutlich schlechter?")
st.caption("Dieselben vorgerechneten Instanzen auf der gewählten Karte, verglichen nur dort, wo CBS das Optimum gefunden hat. „Mit Umstellen“: Wer "
           "keinen Weg findet, rückt an die Spitze, höchstens %d Durchgänge." % C.UMSTELL_VERSUCHE)
st.plotly_chart(build_preis(reihen[karte_name], n), width="stretch", key="preis_chart")
kind, text = ev.verdikt_preis(zeile)
getattr(st, kind)(text)
st.caption("Vorsicht beim Lesen: Je mehr Fahrzeuge, desto mehr Fälle löst CBS nicht. Verglichen werden nur die gelösten, also die leichteren.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Wenige Fahrzeuge** | Die Zahl der Fälle kann mit jedem weiteren Zusammenstoß auf das Doppelte steigen. Die Demo bricht nach ihrem Knotenbudget ab. | `takt-vorrang-demo` (PIBT für viele Fahrzeuge) |
| **Ein Auftrag je Fahrzeug, dann Ruhe** | Im Betrieb kommen laufend neue Aufträge; dann plant man in Zeitfenstern neu. | `wege-reservieren-demo` |
| **Alle fahren pünktlich** | Verspätet sich eines, gilt der Plan so nicht mehr. | `verzoegerte-fahrzeuge-demo` |
| **Nur die Summe zählt** | Die Summe der Ankunftstakte kann ein Fahrzeug lange warten lassen; die Dauer bis zum letzten Fahrzeug wäre eine andere Zielgröße. | nicht in dieser Demo |
| **Die einfache Fassung von CBS** | Es gibt bekannte Verbesserungen (Vorrang für Kardinalkonflikte, Regeln für Gänge und Symmetrien, Schranken-Heuristiken). Sie sind hier nicht gebaut; was sie hier brächten, ist nicht gemessen. | nicht in dieser Demo |
| **Zwei Flächen, zufällige Starts und Ziele** | Andere Flächen, breitere Gänge oder wenige Übergabeplätze sind nicht gemessen. | nicht in dieser Demo |
| **Vergleich mit dem Optimum** | Die Prozentzahlen gibt es nur für die Fälle, die CBS gelöst hat, also für die leichteren. | nicht in dieser Demo |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben** ist die Fläche als Graph $G = (V, E)$ aus den befahrbaren Feldern und für jedes der $N$ Fahrzeuge ein Start $s_i$ und ein Ziel $z_i$.
**Gesucht** sind Wege $p_i(0), p_i(1), \dots$ mit $p_i(0) = s_i$, die ab einem Takt $T_i$ am Ziel bleiben und nirgends zusammenstoßen, sodass die
Summe $\sum_i T_i$ möglichst klein ist.

**Regeln je Takt.** $p_i(t+1)$ ist $p_i(t)$ oder ein Nachbarfeld. Verboten sind $p_i(t) = p_j(t)$ und der Tausch
$p_i(t+1) = p_j(t),\ p_j(t+1) = p_i(t)$ für $i \ne j$.

**Ein Fall (Knoten des Baums)** ist eine Menge von Verboten $(i, v, t)$ („$i$ nicht auf $v$ in Takt $t$“) bzw. $(i, u, v, t)$ („$i$ fährt nicht im Schritt von Takt $t$
nach $t+1$ von $u$ nach $v$“). Sein Wert $c$ ist $\sum_i T_i$ der kürzesten Wege, die nur die eigenen Verbote beachten.

**Verzweigen.** Zum frühesten Zusammenstoß von $i$ und $j$ entstehen zwei Kinder, eines mit dem Verbot für $i$, eines mit dem für $j$.

**Warum das optimal ist.** Kein gültiger Plan kann beide Verbote verletzen; jeder gültige Plan eines Falls liegt also in einem seiner Kinder. Ein Kind hat mehr
Verbote als der Elternfall, sein $c$ ist nicht kleiner. Die Bestensuche nach $c$ findet deshalb als ersten konfliktfreien Fall einen mit kleinstem $\sum_i T_i$,
und das $c$ des zuletzt entnommenen Falls ist stets eine untere Schranke.

| Zeichen | Bedeutung |
|---|---|
| $N$ | Zahl der Fahrzeuge |
| $p_i(t)$ | Feld des Fahrzeugs $i$ nach $t$ Takten |
| $s_i$, $z_i$ | Start und Ziel |
| $T_i$ | Ankunftstakt: ab hier bleibt $i$ am Ziel |
| $c$ | Summe der Ankunftstakte eines Falls |

**Umsetzung hier.** Bei gleichem $c$ kommt zuerst der Fall mit weniger Zusammenstößen; bei gleich langen Einzelwegen der Weg, der seltener mit den anderen
zusammenstößt. Der Einzelweg ist eine A*-Suche über (Feld, Takt).

**Literatur.** G. Sharon, R. Stern, A. Felner, N. R. Sturtevant (2015): Conflict-based search for optimal multi-agent pathfinding. Artificial Intelligence
219, S. 40–66. Zum Begriff der Aufgabe: R. Stern u. a. (2019): Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks,
[arXiv:1906.08291](https://arxiv.org/abs/1906.08291).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
