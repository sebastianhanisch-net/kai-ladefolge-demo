"""Freiheit in der Ladefolge: Wer darf als Nächster kommen? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ereignisdiskretes Modell der Seeseite eines Containerterminals (Brücken, Fahrzeuge, Stapelkräne), hier nur beim Laden. Alle Anlagenwerte sind Annahmen;
das Modell ist nicht validiert. Kern: tk_*.py und ts_*.py (Kopie aus der gemeinsamen Quelle der Reihe), Seite und Auswertung: lfg_*.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden

import lfg_constants as C
import lfg_evaluation as ev
import lfg_visualization as vis
import tk_szene
from lfg_layout import dunkles_design, kopf_css
from lfg_pdf_export import bericht
from lfg_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

komma = ev.komma
STUECK_1 = "https://sebastianhanisch-kai-entkopplung-demo.streamlit.app"
STUECK_2 = "https://sebastianhanisch-kai-zuteilung-demo.streamlit.app"
STUECK_3 = "https://sebastianhanisch-kai-vorab-demo.streamlit.app"

st.set_page_config(page_title="Freiheit in der Ladefolge am Kai – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)
def _vorgerechnet():
    return ev.lade_precomputed()


@st.cache_data(show_spinner=False, max_entries=32)
def _lauf(bauart, fahrzeuge, stillstand, k, regel, seed):
    """Ein Lauf, auf das eingedampft, was die Seite braucht (das Protokoll selbst wäre zu groß für den Zwischenspeicher)."""
    r = ev.einzellauf(ev.anlage(bauart, fahrzeuge, stillstand), seed, k, regel)
    von = max(0, r.stand_ms - C.SZENE_VERKLEMMT_S * 1000) if r.verklemmt else C.SZENE_AB_H * 3_600_000
    try:
        r.szene = tk_szene.szene(r.kopf, r.saetze, von=von)
    except Exception:                                   # eine Draufsicht für einen Lauf, der früh stehen bleibt, ist nur ein Zusatz
        r.szene = None
    r.kopf, r.saetze = None, None
    return r


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in lfg_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚢 Freiheit in der Ladefolge: Wer darf als Nächster kommen?")
st.markdown(
    """
Beim Laden holt der Stapelkran die Container aus dem Stapel, ein Fahrzeug bringt sie zur Containerbrücke. Im Modell steht die **Ladefolge** der Brücke fest (der Stauplan des
Schiffs), und das nächste freie Fahrzeug bekommt immer den **nächsten Container der Folge**, auch wenn der Kran an dessen Block gerade Schlange hat, während andere Krane leer
stehen. Diese Demo fragt: **Was ist es wert, wenn für einen Kranauftrag einer der nächsten k Container gewählt werden darf**, und kommt es auf die Freiheit an oder auf die
Regel, nach der gewählt wird? Alle Anlagenwerte sind **angenommen**; das Modell ist **nicht validiert**. Viertes Stück der Reihe zum Containerterminal, nach
[Wie viele Fahrzeuge braucht eine Brücke?](%s), [Zählen oder rechnen](%s) und [Vorab auslagern](%s)
""" % (STUECK_1, STUECK_2, STUECK_3)
)

with st.expander("So funktioniert die Anlage", expanded=True):
    st.markdown(
        """
Drei Brücken **laden** ein Schiff, je Brücke 500 Container. Eine Brücke braucht je Container eine zufällige Zeit auf der **Schiffsseite** und 30 s für die
**Übergabe** an Land. Das Lager hat sechs Blöcke mit je einem **Stapelkran**; jeder Container hat einen zufällig gezogenen Platz in einem Block, vier Übergabeplätze je Block.
Alle Fahrzeuge bilden einen gemeinsamen Pool. Wird eines frei, bekommt es die Brücke mit den wenigsten Containern unterwegs (Regel aus dem ersten Stück) und
fährt leer zum Block des Containers, der ihm zugeteilt wird. Der Kran stellt den Container auf einen Übergabeplatz, das Fahrzeug nimmt ihn dort auf und bringt ihn zur Brücke.
Beim Laden darf eine Brücke höchstens vier Container voraus bestellt haben (**Auftragsfenster**). Die Brücke verlädt die Container in der Reihenfolge, in der sie zugeteilt wurden.

**Die drei Bauarten** unterscheiden sich darin, wo der Container am Block abgesetzt wird: beim **ATT ohne Rahmen** direkt auf das wartende Fahrzeug, beim **ATT mit Übergaberahmen**
auf einen Rahmen, unter den das Fahrzeug fährt, beim **Straddle Carrier** auf den Boden, wo das Fahrzeug ihn selbst aufnimmt.

**Freiheit k.** Mit k = 1 bekommt das Fahrzeug den nächsten Container der Folge (**feste Folge**, wie in den ersten Stücken). Mit k > 1 darf es einer der **nächsten k noch nicht
zugeteilten Container** der Brücke sein; er rückt dann an die Stelle des nächsten. Kein Container kommt dabei mehr als k − 1 Stellen später als in der festen Folge
(ist der Container mit der Nummer Stelle − k + 1 noch nicht zugeteilt, kommt er als Nächster). Die Summe der Dauern je Brücke ändert sich nicht, nur die Reihenfolge.

**Wahlregeln** (der Terminalzustand im Moment der Zuteilung ist bekannt, die Dauern der Schiffsseite nicht): **Kürzeste Kranschlange** wählt den Container, dessen Block die wenigsten
offenen Kranaufträge hat (plus einen, wenn der Kran dort gerade arbeitet); **Nächster Block** den mit der kürzesten Leerfahrt des Fahrzeugs; **Zufall** wählt unter den k zufällig
(nur als Kontrolle: Freiheit ohne Kenntnis des Zustands).

**Gemessen** wird der **Umschlag je Brückenstunde**: 500 Container geteilt durch die Stunden, bis die **letzte** Brücke fertig ist. Als Obergrenze steht daneben
die **Brückengrenze**: der Umschlag, den die Brücken allein aus ihren eigenen Zeiten schaffen würden, wenn nie eine auf ein Fahrzeug wartet.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Anlage")
    bauart = st.radio("Bauart", C.BAUARTEN, key="bauart", format_func=C.BAUART_NAME.get)
    fahrzeuge = st.select_slider("Fahrzeuge je Brücke", C.FLOTTEN, key="fahrzeuge", help="Der Pool aller Fahrzeuge ist dreimal so groß.")
    stillstand = st.toggle("Brückenstillstände", key="stillstand",
                           help="Bei 1 % der Container steht die Brücke zusätzlich, im Mittel 330 s (Häufigkeit und Dauer angenommen).")
    st.header("🔀 Ladefolge")
    regel_a = st.radio("Wahlregel A", C.REGELN, key="regel_a", format_func=C.REGEL_NAME.get,
                       help="Wie unter den k Containern gewählt wird. Bei k = 1 gibt es nichts zu wählen.")
    k_a = st.select_slider("Freiheit k A", C.KS, key="k_a", help="Einer der nächsten k noch nicht zugeteilten Container darf gewählt werden. 1 ist die feste Folge.")
    regel_b = st.radio("Wahlregel B (Vergleich)", C.REGELN, key="regel_b", format_func=C.REGEL_NAME.get)
    k_b = st.select_slider("Freiheit k B (Vergleich)", C.KS, key="k_b",
                           help="Bekommt dieselben Container und dieselben Zeiten der Brücke. Gleiche Wahl wie A: nur ein Ergebnis.")
    st.caption("Übergabeplätze (4), Auftragsfenster (4), 3 Brücken und 6 Blöcke sind fest.")
    st.markdown("**Containerliste dieses Laufs**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1)
    st.button("🎲 Neue Containerlisten erzeugen", width="stretch", on_click=randomize_seed)
    st.caption("Ändert nur den einen Lauf (Draufsicht und Kennzahlen). Die Mittel und Experimente beruhen auf festen Zufalls-Seeds.")

sync_query_params({"bauart": bauart, "fahrzeuge": int(fahrzeuge), "stillstand": bool(stillstand), "regel_a": regel_a, "k_a": int(k_a),
                   "regel_b": regel_b, "k_b": int(k_b), "seed": int(seed)})

daten = _vorgerechnet()
wahl_a, wahl_b = ev.normiert(int(k_a), regel_a), ev.normiert(int(k_b), regel_b)
zwei = wahl_a != wahl_b
gezeigt = [wahl_a, wahl_b] if zwei else [wahl_a]


def text_von(wahl, kurz=False):
    return ev.lauf_text(wahl[0], wahl[1], kurz)


with st.spinner("Läufe werden gerechnet …"):
    laeufe = {w: _lauf(bauart, int(fahrzeuge), bool(stillstand), w[0], w[1], int(seed)) for w in gezeigt}


def _vorgerechnete_werte(wahl, feld="ganz"):
    return ev.werte(daten, bauart, int(fahrzeuge), bool(stillstand), wahl[0], wahl[1], feld)


def _mittel(wahl, feld):
    w = ev.beendet(_vorgerechnete_werte(wahl, feld))
    return ev.mittel(w) if w else None


def _mittel_text(wahl, feld, einheit="", stellen=1):
    m = _mittel(wahl, feld)
    return "Mittel: –" if m is None else "Mittel: %s%s" % (komma(m, stellen), einheit)


# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗺️ Draufsicht")
if zwei:
    welche = st.radio("Gezeigt wird", gezeigt, horizontal=True, key="draufsicht_lauf", format_func=text_von)
else:
    welche = wahl_a
if laeufe[welche].szene:
    wann = ("die letzten 30 Minuten vor der Verklemmung" if laeufe[welche].verklemmt
            else "30 Minuten, beginnend %d Stunden nach Beginn des Laufs" % C.SZENE_AB_H)
    gleich = zwei and not any(laeufe[w].verklemmt for w in gezeigt)
    st.caption("%s; %sdieselbe Containerliste und dieselben Zeiten der Brücke. Die Draufsicht rechnet nichts, sie "
               "spielt das Protokoll des Laufs ab. Die Zähler darin gelten nur für diesen Ausschnitt. Container erscheinen in der Reihenfolge der Zuteilung; "
               "mit k > 1 ist das nicht die Reihenfolge der festen Folge (unten das Diagramm der Ladefolge)."
               % (wann, "für beide Läufe derselbe Zeitpunkt, " if gleich else ""))
    st.iframe(tk_szene.seite([("%s, %d Fahrzeuge je Brücke" % (text_von(welche), fahrzeuge), laeufe[welche].szene)], dunkles_design()), height="content")
else:
    st.warning("Keine Draufsicht für diesen Lauf.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption("Große Zahl: der eine Lauf mit dem eingestellten Zufalls-Seed. Darunter: Mittel über %d vorgerechnete Läufe mit festen Zufalls-Seeds."
           % len(C.MESS_SEEDS))

a, b = laeufe[wahl_a], laeufe[wahl_b] if zwei else None
spalten = st.columns(len(gezeigt))
for spalte, w in zip(spalten, gezeigt):
    lauf = laeufe[w]
    with spalte:
        st.markdown("**%s: %s**" % ("A" if w == wahl_a else "B", text_von(w)))
        if lauf.verklemmt:
            st.error("Verklemmt nach %s h." % komma(lauf.stand_ms / 3_600_000))
            continue
        v = lauf.werte
        ref = b if (zwei and w == wahl_a and not b.verklemmt) else None
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m1.metric("Umschlag je Brückenstunde", komma(v["ganz"]),
                  delta=("%s %% gegen B" % ev.vorzeichen(100 * (v["ganz"] / ref.werte["ganz"] - 1))) if ref else None,
                  help="500 Container je Brücke geteilt durch die Stunden, bis die letzte Brücke fertig ist.")
        m1.caption(_mittel_text(w, "ganz"))
        m2.metric("Letzte Brücke fertig nach", "%s h" % komma(max(z[-1] for z in lauf.fertigzeiten) / 3_600_000))
        m2.caption("Erste fertig nach %s h" % komma(min(z[-1] for z in lauf.fertigzeiten) / 3_600_000))
        m3.metric("Wartezeit eines Kranauftrags", "%s s" % komma(v["kran"], 0),
                  help="Von der Zuteilung des Containers an ein Fahrzeug (da entsteht der Kranauftrag), bis der Stapelkran ihn beginnt; Mittel über alle Container.")
        m3.caption(_mittel_text(w, "kran", " s", 0))
        m4.metric("Wartezeit des Fahrzeugs am Block", "%s s" % komma(v["warten"], 0),
                  help="Vom Eintreffen des Fahrzeugs am Block, bis sein Container bereit ist (Rahmen, Straddle: Beginn der Aufnahme; ATT ohne Rahmen: der Kran hat ihn aufgesetzt).")
        m4.caption(_mittel_text(w, "warten", " s", 0))
        st.caption("Zuteilungen, bei denen nicht der kleinste noch offene Container der festen Folge gewählt wurde: %s %%" % komma(100 * v["abw"], 0))

art_einzel, text_einzel = ev.verdict_einzel(text_von(wahl_a), a, text_von(wahl_b) if zwei else None, b)
getattr(st, art_einzel)(text_einzel)
text_paar = None
if zwei:
    art_paar, text_paar = ev.verdict_paar(text_von(wahl_a), text_von(wahl_b), _vorgerechnete_werte(wahl_a), _vorgerechnete_werte(wahl_b))
    getattr(st, art_paar)(text_paar)

st.markdown("**Ladefolge der Brücke 1 in diesem Lauf**")
st.caption("Jeder Punkt ist eine Zuteilung: waagerecht die Stelle (der wievielte Container zugeteilt wird), senkrecht die Nummer des Containers in der festen Folge. "
           "Punkte auf der gestrichelten Diagonale: kein Eingriff. Gezeigt werden die ersten %d Stellen." % C.FOLGE_STELLEN)
st.plotly_chart(vis.ladefolge([("%s: %s" % ("A" if w == wahl_a else "B", text_von(w)), "#c4652f" if w == wahl_a else "#1f7a6d", laeufe[w].folge) for w in gezeigt]),
                width="stretch", key="ladefolge")

kennzahlen = []
for w in gezeigt:
    lauf = laeufe[w]
    kennzahlen.append((text_von(w), "verklemmt nach %s h" % komma(lauf.stand_ms / 3_600_000) if lauf.verklemmt else
                       "%s Container je Brückenstunde, letzte Brücke fertig nach %s h, Wartezeit eines Kranauftrags %s s"
                       % (komma(lauf.werte["ganz"]), komma(max(z[-1] for z in lauf.fertigzeiten) / 3_600_000), komma(lauf.werte["kran"], 0))))
einstellungen = [("Bauart", C.BAUART_NAME[bauart]), ("Fahrzeuge je Brücke", int(fahrzeuge)), ("Brückenstillstände", "an" if stillstand else "aus"),
                 ("Übergabeplätze je Block", C.PLAETZE), ("Auftragsfenster", C.FENSTER), ("Zufalls-Seed", int(seed))]
st.download_button("📄 Bericht als PDF", data=bericht("Freiheit in der Ladefolge am Kai", einstellungen, kennzahlen, [t for t in (text_einzel, text_paar) if t]),
                   file_name="freiheit_in_der_ladefolge.pdf", mime="application/pdf", on_click="ignore")

st.markdown("---")

lage = "Stillstände %s" % ("an" if stillstand else "aus")
r_ref = regel_a                                          # Experimente 1, 3, 4 und 5 zeigen die Regel A
k_ref = int(k_a) if int(k_a) > 1 else C.K_VERGLEICH      # und deren k (bei fester Folge A: k = 8)


def _m(bauart_, fz, k, regel=None, feld="ganz"):
    """Mittel über die beendeten Läufe eines vorgerechneten Falls; None, wenn kein Lauf beendet ist."""
    w = ev.beendet(ev.werte(daten, bauart_, fz, bool(stillstand), k, regel or r_ref, feld))
    return ev.mittel(w) if w else None


def _k(x, stellen=1, einheit=""):
    """Zahl mit Komma; „–“, wenn in dem Fall kein Lauf beendet ist (alle verklemmt)."""
    return "–" if x is None else komma(x, stellen) + einheit


def _tabelle(kopf, zeilen):
    return "\n".join(["| %s |" % " | ".join(kopf), "|%s|" % "|".join("---" for _ in kopf)] + ["| %s |" % " | ".join(z) for z in zeilen])


# --- Hinweis auf verklemmte Läufe in den Mitteln -----------------------------------------------------------------------------------------------

_steckt = [(bt, f, k, rg, ev.verklemmt(ev.werte(daten, bt, f, bool(stillstand), k, rg))) for bt in C.BAUARTEN for f in C.FLOTTEN for k in C.KS
           for rg in (C.REGELN if k > 1 else ("W1",))]
_steckt = [t for t in _steckt if t[4]]
if _steckt:
    st.warning("**In den vorgerechneten Läufen verklemmen einige Läufe (%s):** %s. Die Mittel sind dann nur Mittel der Läufe, die durchkamen; Gewinne mit Stern vergleichen nur "
               "die Zufalls-Seeds, in denen beide Läufe durchkamen, und zählen nie als deutlich."
               % (lage, "; ".join("%s, %d Fahrzeuge, %s: %d von %d Läufen" % (C.BAUART_KURZ[bt], f, ev.lauf_text(k, rg, True), z, len(C.MESS_SEEDS))
                                  for bt, f, k, rg, z in _steckt[:12])))

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie viel bringt Freiheit?")
st.caption("Umschlag je Brückenstunde über der Freiheit k, je Fahrzeugzahl eine Linie; Wahlregel: %s (links bei A einstellbar), %s. Mittel über %d Zufalls-Seeds; "
           "die gestrichelte Linie ist die Brückengrenze." % (C.REGEL_NAME[r_ref], lage, len(C.MESS_SEEDS)))
je1 = {bt: {f: {k: _m(bt, f, k) for k in C.KS} for f in C.FLOTTEN} for bt in C.BAUARTEN}
g_mittel = ev.mittel(ev.grenze(daten, bool(stillstand)))
st.plotly_chart(vis.umschlag_ueber_k(je1, g_mittel), width="stretch", key="umschlag")
je_ref = {(bt, f): ev.gewinn(daten, bt, f, bool(stillstand), k_ref, r_ref) for bt in C.BAUARTEN for f in C.FLOTTEN}
art, text = ev.verdict_freiheit(je_ref, k_ref, r_ref)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Zählt die Freiheit oder die Regel?")
st.caption("Bei k = %d: Umschlag je Brückenstunde (Mittel über %d Zufalls-Seeds) und in Klammern der Gewinn gegen die feste Folge, %s. Fett: deutlich (mindestens %d %% "
           "und mindestens %d Standardfehler)." % (C.K_VERGLEICH, len(C.MESS_SEEDS), lage, C.DEUTLICH_PROZENT, C.DEUTLICH_SE))
zeilen, je2 = [], {rg: {} for rg in C.REGELN}
for bt in C.BAUARTEN:
    for f in C.FLOTTEN:
        zellen = [_k(_m(bt, f, 1))]
        for rg in ("W0", "W2", "W1"):
            v = ev.gewinn(daten, bt, f, bool(stillstand), C.K_VERGLEICH, rg)
            je2[rg][(bt, f)] = v
            zellen.append("%s (%s)" % (_k(_m(bt, f, C.K_VERGLEICH, rg)), ev.gewinn_text(v, fett=True)))
        zeilen.append(["%s, %d Fahrzeuge" % (C.BAUART_KURZ[bt], f)] + zellen)
st.markdown(_tabelle(["Bauart, Fahrzeuge je Brücke", "Feste Folge (k = 1)", C.REGEL_NAME["W0"], C.REGEL_NAME["W2"], C.REGEL_NAME["W1"]], zeilen))
art, text = ev.verdict_regeln(je2, C.K_VERGLEICH)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Spart Freiheit Fahrzeuge?")
st.caption("Umschlag je Brückenstunde (Mittel über %d Zufalls-Seeds), Wahlregel %s, %s. Fett: mit weniger Fahrzeugen als die größte Flotte mindestens %d %% von deren Wert "
           "bei fester Folge." % (len(C.MESS_SEEDS), C.REGEL_NAME[r_ref], lage, round(100 * C.FAHRZEUGE_GLEICH)))
ks3 = (1,) + C.K_FLOTTE
je3 = {}
for bt in C.BAUARTEN:
    ziel = _m(bt, max(C.FLOTTEN), 1)
    tab = {(f, k): _m(bt, f, k) for f in C.FLOTTEN for k in ks3}
    je3[bt] = (ziel, tab)
    zeilen = []
    for f in C.FLOTTEN:
        zellen = []
        for k in ks3:
            zelle = _k(tab[(f, k)])
            hell = k > 1 and f < max(C.FLOTTEN) and tab[(f, k)] is not None and ziel is not None and tab[(f, k)] >= C.FAHRZEUGE_GLEICH * ziel
            zellen.append("**%s**" % zelle if hell else zelle)
        zeilen.append(["%d" % f] + zellen)
    st.markdown("**%s**\n\n" % C.BAUART_NAME[bt] + _tabelle(["Fahrzeuge je Brücke"] + ["feste Folge" if k == 1 else "k = %d" % k for k in ks3], zeilen))
art, text = ev.verdict_fahrzeuge(je3, r_ref)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wo hört es auf?")
st.caption("Gewinn gegen die feste Folge in Prozent über der Freiheit k (Wahlregel %s, %s); darunter für %d Fahrzeuge je Brücke, was sich ändert, und wie nah der Umschlag "
           "an die Brückengrenze kommt." % (C.REGEL_NAME[r_ref], lage, fahrzeuge))
je4 = {bt: {f: {k: None if je1[bt][f][k] is None or je1[bt][f][1] is None else 100 * (je1[bt][f][k] / je1[bt][f][1] - 1) for k in C.KS_FREI}
            for f in C.FLOTTEN} for bt in C.BAUARTEN}
st.plotly_chart(vis.gewinn_ueber_k(je4), width="stretch", key="gewinn")
for bt in C.BAUARTEN:
    zeilen = []
    for k in C.KS:
        m_k, m_1 = _m(bt, int(fahrzeuge), k), _m(bt, int(fahrzeuge), 1)
        zeilen.append(["feste Folge" if k == 1 else str(k), _k(m_k), "–" if k == 1 or m_k is None or m_1 is None else "%s %%" % ev.vorzeichen(100 * (m_k / m_1 - 1)),
                       "–" if m_k is None else "%s %%" % komma(100 * m_k / g_mittel, 0), _k(_m(bt, int(fahrzeuge), k, feld="kran"), 0, " s"),
                       _k(_m(bt, int(fahrzeuge), k, feld="warten"), 0, " s")])
    st.markdown("**%s**\n\n" % C.BAUART_NAME[bt] + _tabelle(["Freiheit k", "Umschlag", "Gewinn", "Anteil an der Brückengrenze", "Wartezeit eines Kranauftrags",
                                                              "Wartezeit des Fahrzeugs am Block"], zeilen))
je_grenze = {bt: ({k: ev.mittel([je1[bt][f][k] for f in C.FLOTTEN]) if all(je1[bt][f][k] is not None for f in C.FLOTTEN) else None for k in C.KS}, g_mittel)
             for bt in C.BAUARTEN}
art, text = ev.verdict_grenze(je_grenze, r_ref)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Alle Einstellungen")
st.caption("Gewinn gegen die feste Folge in Prozent, Wahlregel %s, %s. Fett: deutlich (mindestens %d %% und mindestens %d Standardfehler). Ein Stern: mindestens ein Lauf ist "
           "verklemmt; verglichen sind nur die Zufalls-Seeds, in denen beide durchkamen, und das gilt nie als deutlich." % (C.REGEL_NAME[r_ref], lage, C.DEUTLICH_PROZENT, C.DEUTLICH_SE))
zeilen, je5 = [], {}
for bt in C.BAUARTEN:
    for f in C.FLOTTEN:
        zellen = []
        for k in C.KS_FREI:
            v = ev.gewinn(daten, bt, f, bool(stillstand), k, r_ref)
            zellen.append(ev.gewinn_text(v, fett=True))
            if k == k_ref:
                je5[(bt, f)] = v
        zeilen.append(["%s, %d Fahrzeuge" % (C.BAUART_KURZ[bt], f), _k(_m(bt, f, 1))] + zellen)
st.markdown(_tabelle(["Bauart, Fahrzeuge je Brücke", "feste Folge (Container je Brückenstunde)"] + ["k = %d" % k for k in C.KS_FREI], zeilen))
art, text = ev.verdict_alle(je5, k_ref, r_ref)
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| **Keine Betriebsdaten:** Zeiten, Wege und Häufigkeiten sind angenommen | Die Zahlen zeigen, wie sich dieses Modell verhält, nicht was ein bestimmtes Terminal leistet. In der (KI-gestützten) Recherche zu dieser Demo ist keine Quelle aufgetaucht, die die Wirkung einer freien Ladefolge in dieser Anlage misst. |
| **Der Ausgangspunkt ist einfach:** die feste Folge, ohne dass die Zuteilung den Zustand der Krane ansieht | Der Gewinn ist der Wert von Freiheit **und** Kenntnis der Kranlast zusammen, nicht gegenüber der heutigen Praxis. Freiheit ohne Kenntnis bringt hier nichts (die Blöcke sind unabhängig gezogen): Die Zufallswahl ändert im Mittel nichts (Experiment „Zählt die Freiheit oder die Regel?“). |
| **Die Blöcke der Container sind zufällig gezogen** (je Container unabhängig, gleich wahrscheinlich) | Ein echter Stauplan hat Struktur; wie viel vom Gewinn dort bleibt, ist nicht untersucht. |
| **Die Obergrenze ist angenommen:** kein Container kommt mehr als k − 1 Stellen später | Stabilität und Gewichtsverteilung des Schiffs sind nicht modelliert; große k (bis 64) entsprechen keinem Stauplan, sie zeigen, wo der Gewinn aufhört. |
| **Die Wahl sieht nur den Zustand im Moment der Zuteilung** | Keine Vorausschau, kein Optimieren über mehrere Zuteilungen; die Dauern der Schiffsseite sind der Regel unbekannt. |
| **Kein Vorab-Auslagern:** der Kran beginnt erst, wenn dem Container ein Fahrzeug zugeteilt ist | Ob sich Freiheit und Vorab (drittes Stück) addieren oder überdecken, ist nicht gemessen. |
| **Nur Laden, feste Anlage:** 3 Brücken, 6 Blöcke, 4 Übergabeplätze, Auftragsfenster 4 | Ob der Gewinn in größeren Anlagen größer oder kleiner ist, ist nicht untersucht. Mit 8 statt 4 Plätzen war der Umschlag in der Vormessung in allen 2 160 verglichenen Läufen gleich; auf den Zufalls-Seeds der Demo (nur W1, k = 1 und 8) in 2 399 von 2 400 Läufe-Paaren, im letzten um weniger als 0,01 % verschieden. |
| **Regeln fest:** Fahrzeuge nach Zählen (erstes Stück), Stapelkran nimmt den am längsten wartenden Auftrag | Andere Regeln sind mit Freiheit nicht untersucht. |
| **Kein Verkehr, keine Navigation:** Fahrzeuge fahren durcheinander hindurch | Nur ein pauschaler Zeitfaktor, wie in den ersten Stücken. |
| **Keine Verklemmung gefunden, bewiesen ist nichts** | Bei der Suche (15 840 Läufe mit 1, 2 und 4 Plätzen, k bis 128, andere Zufalls-Seeds) und in den vorgerechneten Läufen kam keine vor. |
| **Keine Landseite, kein anderer Kranauftrag:** Der Kran hat beim Laden nur diese Aufträge | Mit anderer Kranarbeit kann der Gewinn kleiner ausfallen. |
"""
)

st.markdown("---")

with st.expander("📐 Modellbeschreibung (Skizze)"):
    st.markdown(
        r"""
Dies ist eine Skizze; sie nennt die wesentlichen Werte, nicht jede Ablaufregel. Zeit läuft ereignisgesteuert in ganzen Millisekunden. Anlage, Fahrzeiten,
Brücke, Block und Stapelkran sind die des ersten Stücks mit dessen Standardwerten.

**Maß:** Mit $T_b$ als Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat, ist der Umschlag je Brückenstunde

$$U = \frac{500}{\max_b T_b / 3600\,\text{s}}$$

**Brückengrenze:** dasselbe Maß mit den Fertigzeiten, die allein aus den gezogenen Dauern der Schiffsseite und der Übergabe folgen, wenn keine Brücke wartet.
Sie hängt nicht von der Reihenfolge ab.

**Freiheit:** Bei der Zuteilung an die Brücke $b$ mit $z$ schon zugeteilten Containern sind die Kandidaten die ersten $k$ noch nicht zugeteilten Container
$C_z$ (nach Nummer in der festen Folge). Ist der kleinste Kandidat $\le z - k + 1$, wird er gewählt. Sonst wählt die Regel:

$$c = \arg\min_{i \in C_z} \big(L(\text{Block}(i)),\, i\big) \qquad \text{bzw.} \qquad c = \arg\min_{i \in C_z} \big(t(\text{Fahrzeug} \to \text{Block}(i)),\, i\big)$$

Dabei ist $L$ die Zahl offener Kranaufträge des Blocks plus eins, wenn sein Stapelkran gerade arbeitet, und $t$ die Leerfahrzeit; bei Gleichstand gilt die kleinere Nummer.
Die Zufallsregel wählt aus den $k$ Kandidaten gleich wahrscheinlich. Mit $k = 1$ ist der Lauf bitgleich dem Ablauf der ersten Stücke.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
