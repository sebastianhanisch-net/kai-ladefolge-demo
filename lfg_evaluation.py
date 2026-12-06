"""Läufe auswerten: Einzellauf, Kennzahlen, vorgerechnete Werte, Vergleiche und Urteils-Texte.

Alles ohne Streamlit, damit App, Vorrechnen und Tests dieselben Funktionen benutzen.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import lfg_constants as C
import tk_anlage as an
import tk_masse as tm
import ts_frei

PRECOMPUTED = Path(__file__).resolve().parent / "precomputed.json"
FELDER = ("ganz", "kran", "warten", "abw")


def anlage(bauart: str, fahrzeuge: int, stillstand: bool, n_container: int = C.N_CONTAINER) -> an.Anlage:
    """`fahrzeuge` zählt je Brücke; die Anlage bekommt die Summe über die drei Brücken als gemeinsamen Pool."""
    return an.Anlage(variante=bauart, betrieb=an.LADEN, n_fahrzeuge=C.N_BRUECKEN * fahrzeuge, plaetze_block=C.PLAETZE, stillstand=stillstand,
                     fenster=C.FENSTER, n_container=n_container)


def normiert(k: int, regel: str) -> tuple:
    """Bei der festen Folge (k = 1) hat die Regel keine Wirkung: sie steht dann immer auf W1, damit gleiche Läufe gleich heißen."""
    return (1, "W1") if k == 1 else (k, regel)


def lauf_text(k: int, regel: str, kurz: bool = False) -> str:
    if k == 1:
        return "Feste Folge"
    return "%s, k = %d" % ((C.REGEL_KURZ if kurz else C.REGEL_NAME)[regel], k)


# ------------------------------------------------------------------ Kennzahlen eines Laufs

def umschlag_ganz(je_bruecke, n_container: int) -> float:
    """Hauptmaß: Container je Brücke geteilt durch die Stunden, bis die LETZTE Brücke fertig ist."""
    return n_container / (max(z[-1] for z in je_bruecke) / tm.STUNDE_MS)


def block_warten(saetze, a: an.Anlage) -> float:
    """Mittlere Wartezeit des Fahrzeugs am Block in Sekunden: vom Eintreffen, bis sein Container bereit ist.
    Rahmen und Straddle: bereit = der Container liegt (Beginn der Aufnahme). ATT ohne Rahmen: bereit = der Kran hat ihn auf das Fahrzeug gesetzt."""
    att = a.block_wie_att
    aktuell, ankunft, bereit = {}, {}, {}
    for satz in saetze:
        art, t = satz[0], satz[1]
        if art == "zuteilung":
            aktuell[satz[2]] = (satz[3], satz[4])
        elif art == "ankunft" and satz[3] >= a.n_bruecken and satz[2] in aktuell:
            ankunft.setdefault(aktuell[satz[2]], t)
        elif art == ("block_ab" if att else "platz_aus") and not att:
            bereit[(satz[3], satz[4])] = t - a.fz_aufnehmen_ms
        elif art == "kran_e" and att:
            bereit[(satz[3], satz[4])] = t
    if not ankunft:
        return 0.0
    return sum(max(0, bereit[s] - t) for s, t in ankunft.items()) / len(ankunft) / 1000


def kran_warten(erg, a: an.Anlage) -> float:
    """Mittlere Wartezeit eines Kranauftrags in Sekunden: von der Zuteilung des Containers bis der Stapelkran ihn beginnt."""
    zuteilung, n = {}, [0] * a.n_bruecken
    for t, _, b in erg.zuteilungen:
        zuteilung[(b, n[b])] = t
        n[b] += 1
    w = [t - zuteilung[(b, m)] for t, _, b, m in erg.kranstarts if (b, m) in zuteilung]
    return sum(w) / len(w) / 1000 if w else 0.0


@dataclass
class Einzellauf:
    anlage: object
    seed: int
    k: int
    regel: str
    verklemmt: bool
    werte: dict | None              # FELDER
    fertigzeiten: list              # je Brücke die Fertigzeiten in ms (bei einem verklemmten Lauf nur die bis zum Stand)
    kopf: dict
    saetze: list
    stand_ms: int = 0               # Zeitpunkt des letzten Ereignisses
    folge: list = None              # Brücke 1: Nummer des Containers an den ersten Stellen der Zuteilung


def einzellauf(a: an.Anlage, seed: int, k: int = 1, regel: str = "W1") -> Einzellauf:
    k, regel = normiert(k, regel)
    r, t = ts_frei.laufe(a, seed, k=k, regel=regel, protokoll=True)
    je = tm.zeiten_je_bruecke(r.fertig, a.n_bruecken)
    folge = t.folge[0][:min(t.zugeteilt[0], C.FOLGE_STELLEN)]
    if r.verklemmt:
        return Einzellauf(a, seed, k, regel, True, None, je, r.kopf, r.saetze, r.ende, folge)
    werte = {"ganz": umschlag_ganz(je, a.n_container), "kran": kran_warten(r, a), "warten": block_warten(r.saetze, a),
             "abw": t.abweichungen / (a.n_bruecken * a.n_container)}
    return Einzellauf(a, seed, k, regel, False, werte, je, r.kopf, r.saetze, r.ende, folge)


def grenze_ganz(a: an.Anlage, seed: int) -> float:
    """Brückengrenze G im selben Maß: Umschlag, wenn keine Brücke je wartet (folgt allein aus den gezogenen Dauern, unabhängig von k)."""
    ideal = tm.ideale_zeiten(a, an.zieh_daten(a, seed))
    return umschlag_ganz(ideal, a.n_container)


# ------------------------------------------------------------------ vorgerechnete Werte

def schluessel(bauart: str, fahrzeuge: int, stillstand: bool, k: int = 1, regel: str = "W1") -> str:
    k, regel = normiert(k, regel)
    return "%s|%d|%d|%d|%s" % (bauart, fahrzeuge, int(stillstand), k, regel)


def lade_precomputed(pfad: Path = PRECOMPUTED) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def vorhanden(daten: dict, *args, **kw) -> bool:
    return schluessel(*args, **kw) in daten["laeufe"]


def werte(daten: dict, bauart: str, fahrzeuge: int, stillstand: bool, k: int = 1, regel: str = "W1", feld: str = "ganz") -> list:
    """Werte aller Zufalls-Seeds; verklemmte Läufe stehen als None."""
    return daten["laeufe"][schluessel(bauart, fahrzeuge, stillstand, k, regel)][feld]


def beendet(w: list) -> list:
    return [x for x in w if x is not None]


def verklemmt(w: list) -> int:
    return sum(x is None for x in w)


def grenze(daten: dict, stillstand: bool) -> list:
    return daten["grenze"][str(int(stillstand))]


def mittel(w) -> float:
    return sum(w) / len(w)


def mittel_beendet(w: list) -> float | None:
    """Mittel über die beendeten Läufe; None, wenn kein Lauf beendet ist."""
    b = beendet(w)
    return mittel(b) if b else None


@dataclass(frozen=True)
class Vergleich:
    prozent: float          # (Mittel a − Mittel b) in Prozent von b
    se: float               # Standardfehler der gepaarten Differenz in Prozent von b
    klasse: str             # "besser" | "schlechter" | "etwas besser" | "etwas schlechter" | "offen" | "unvollständig"
    verworfen: int = 0      # Zufalls-Seeds, in denen a oder b verklemmt ist und die deshalb nicht mitzählen

    @property
    def deutlich(self) -> bool:
        return self.klasse in ("besser", "schlechter")

    @property
    def vergleichbar(self) -> bool:
        """Falsch, wenn weniger als zwei Zufalls-Seeds übrig bleiben: dann gibt es weder Prozent noch Standardfehler."""
        return not math.isnan(self.prozent)


def vergleich(a: list, b: list) -> Vergleich:
    """a gegen b, gepaart je Zufalls-Seed. Deutlich: mindestens 2 % und mindestens 2 Standardfehler; „offen“: unter 2 Standardfehlern.
    Zufalls-Seeds, in denen a oder b verklemmt ist (None), fallen aus; gibt es solche, ist das Ergebnis nie „deutlich“ (Klasse „unvollständig“)."""
    paare = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    verworfen = len(a) - len(paare)
    if len(paare) < 2:
        return Vergleich(math.nan, math.nan, "unvollständig", verworfen)
    diff = [x - y for x, y in paare]
    n, m, basis = len(diff), mittel(diff), mittel([y for _, y in paare])
    se = math.sqrt(sum((d - m) ** 2 for d in diff) / (n - 1) / n)
    prozent, se_prozent = 100 * m / basis, 100 * se / basis
    if m == 0 or abs(m) < C.DEUTLICH_SE * se:
        klasse = "offen"
    else:
        richtung = "besser" if m > 0 else "schlechter"
        klasse = richtung if abs(prozent) >= C.DEUTLICH_PROZENT else "etwas " + richtung
    if verworfen:
        klasse = "unvollständig"
    return Vergleich(prozent, se_prozent, klasse, verworfen)


def gewinn_text(v: Vergleich, fett: bool = False) -> str:
    """Zelle für Tabellen: Prozent mit Vorzeichen; „–“ ohne Vergleich; „*“, wenn verklemmte Läufe ausgenommen sind."""
    if not v.vergleichbar:
        return "–"
    t = "%s %%" % vorzeichen(v.prozent) + ("*" if v.verworfen else "")
    return "**%s**" % t if fett and v.deutlich else t


def gewinn(daten: dict, bauart: str, fahrzeuge: int, stillstand: bool, k: int, regel: str, k0: int = 1, regel0: str = "W1") -> Vergleich:
    """Lauf mit (k, regel) gegen den mit (k0, regel0), gepaart je Zufalls-Seed; Standard: gegen die feste Folge."""
    return vergleich(werte(daten, bauart, fahrzeuge, stillstand, k, regel), werte(daten, bauart, fahrzeuge, stillstand, k0, regel0))


# ------------------------------------------------------------------ Darstellung von Zahlen

def komma(x: float, stellen: int = 1) -> str:
    return ("%.*f" % (stellen, x)).replace(".", ",")


def vorzeichen(x: float, stellen: int = 1) -> str:
    """Mit Vorzeichen und echtem Minus; was gerundet null ist, als ±0."""
    text = komma(abs(x), stellen)
    if float(text.replace(",", ".")) == 0:
        return "±" + text
    return ("+" if x > 0 else "−") + text


def aufzaehlung(teile: list) -> str:
    return teile[0] if len(teile) == 1 else ", ".join(teile[:-1]) + " und " + teile[-1]


def kombinationen(n: int) -> str:
    return "1 Kombination" if n == 1 else "%d Kombinationen" % n


# ------------------------------------------------------------------ Urteile (reine Funktionen: (Art, Text))

def verdict_einzel(name_a: str, a: Einzellauf, name_b: str | None, b: Einzellauf | None):
    """Satz zu dem einen Lauf der Seite."""
    for lauf, name in ((a, name_a), (b, name_b)):
        if lauf is not None and lauf.verklemmt:
            return "error", ("„%s“ ist in diesem Lauf verklemmt: Nach %s h geschieht nichts mehr, obwohl noch Container offen sind."
                             % (name, komma(lauf.stand_ms / tm.STUNDE_MS)))
    if b is None:
        return "info", "In diesem einen Lauf schafft „%s“ %s Container je Brückenstunde. Ein Lauf ist kein Mittel." % (name_a, komma(a.werte["ganz"]))
    diff = a.werte["ganz"] - b.werte["ganz"]
    if abs(diff) < 0.05:
        kern = "liegen „%s“ und „%s“ gleichauf" % (name_a, name_b)
    else:
        vorn, hinten = (name_a, name_b) if diff > 0 else (name_b, name_a)
        kern = "schafft „%s“ %s Container je Brückenstunde mehr als „%s“" % (vorn, komma(abs(diff)), hinten)
    return "info", "In diesem einen Lauf %s (dieselben Container, dieselben Dauern der Brücke). Ein Lauf ist kein Mittel." % kern


def verdict_paar(name_a: str, name_b: str, wa: list, wb: list):
    """Mittel über die vorgerechneten Läufe; verklemmte Läufe (None) werden genannt, nicht mitgemittelt."""
    n = len(wa)
    steckt = verklemmt(wa), verklemmt(wb)
    if any(steckt):
        teile = ["„%s“ in %d von %d" % (name, z, n) for name, z in ((name_a, steckt[0]), (name_b, steckt[1])) if z]
        return "warning", "Im Mittel über %d Läufe: verklemmt sind %s Läufen; ein Vergleich der Mittel ist dort nicht möglich." % (n, aufzaehlung(teile))
    v = vergleich(wa, wb)
    fehler = " (Standardfehler %s Prozentpunkte)" % komma(v.se)
    zahl = "%s %%" % vorzeichen(v.prozent) + fehler
    kopf = "Im Mittel über %d Läufe: " % n
    if v.prozent == 0 and v.se == 0:
        return "info", "In allen %d Läufen ergeben „%s“ und „%s“ denselben Umschlag." % (n, name_a, name_b)
    if v.klasse == "offen":
        return "info", kopf + ("zwischen „%s“ und „%s“ ist kein Unterschied zu erkennen: %s, also weniger als zwei Standardfehler."
                               % (name_a, name_b, zahl))
    vorn, hinten = (name_a, name_b) if v.prozent > 0 else (name_b, name_a)
    wert = zahl if v.prozent > 0 else "„%s“ kommt auf %s" % (name_a, zahl)
    if v.deutlich:
        art = "success" if v.prozent > 0 else "warning"
        return art, kopf + "„%s“ liegt deutlich vor „%s“: %s." % (vorn, hinten, wert)
    return "info", kopf + "„%s“ liegt knapp vor „%s“, um weniger als %d %%: %s." % (vorn, hinten, C.DEUTLICH_PROZENT, wert)


def _unvollstaendig(je: dict) -> str:
    n = sum(bool(v.verworfen) for v in je.values())
    if not n:
        return ""
    return (" Mindestens ein Lauf ist verklemmt in %s; das zählt nicht als deutlich, die Prozente (mit * markiert) gelten nur für die Zufalls-Seeds, "
            "in denen beide Läufe durchkamen." % kombinationen(n))


def verdict_freiheit(je: dict, k: int, regel: str):
    """Experiment 1. `je`: (Bauart, Fahrzeuge) → Vergleich von (k, Regel) gegen die feste Folge."""
    vorn = [x for x, v in je.items() if v.klasse == "besser"]
    prozente = [v.prozent for v in je.values() if v.vergleichbar]
    name = "Mit k = %d (%s)" % (k, C.REGEL_NAME[regel])
    if not prozente:
        return "warning", "%s ist in keiner Kombination ein Vergleich möglich, weil zu viele Läufe verklemmt sind.%s" % (name, _unvollstaendig(je))
    kleinste, groesste = min(prozente), max(prozente)
    if len(vorn) == len(je):
        return "success", ("%s liegt der Umschlag in allen %d Kombinationen aus Bauart und Fahrzeugzahl deutlich über dem der festen Folge: "
                           "zwischen %s und %s %%." % (name, len(je), vorzeichen(kleinste), vorzeichen(groesste)))
    return "info", ("%s liegt der Umschlag in %d von %d Kombinationen aus Bauart und Fahrzeugzahl deutlich über dem der festen Folge "
                    "(Unterschiede zwischen %s und %s %%).%s" % (name, len(vorn), len(je), vorzeichen(kleinste), vorzeichen(groesste), _unvollstaendig(je)))


def verdict_regeln(je: dict, k: int):
    """Experiment 2. `je`: Regel → {(Bauart, Fahrzeuge): Vergleich gegen die feste Folge} bei Freiheit k."""
    teile, spannen = [], {}
    for regel in C.REGELN:
        vs = je[regel]
        deutlich = sum(v.klasse == "besser" for v in vs.values())
        pro = [v.prozent for v in vs.values() if v.vergleichbar]
        spannen[regel] = (min(pro), max(pro)) if pro else None
        teile.append("%s in %d von %d Kombinationen deutlich besser als die feste Folge%s"
                     % (C.REGEL_NAME[regel], deutlich, len(vs),
                        " (%s bis %s %%)" % (vorzeichen(min(pro)), vorzeichen(max(pro))) if pro else ""))
    deutlich_w1 = sum(v.klasse == "besser" for v in je["W1"].values())
    art = "success" if deutlich_w1 == len(je["W1"]) else "info"
    zusatz = _unvollstaendig({(r, x): v for r, vs in je.items() for x, v in vs.items()})
    return art, "Bei k = %d: %s.%s" % (k, "; ".join(teile), zusatz)


def verdict_fahrzeuge(je: dict, regel: str):
    """Experiment 3. `je`: Bauart → (Vergleichswert der festen Folge mit der größten Flotte, {(Fahrzeuge, k): Mittel})."""
    teile = []
    for bauart, (ziel, tab) in je.items():
        if ziel is None:
            teile.append("%s: kein Vergleichswert, weil bei fester Folge mit %d Fahrzeugen kein Lauf durchkommt" % (C.BAUART_KURZ[bauart], max(C.FLOTTEN)))
            continue
        ohne = min((f0 for (f0, k0), m in tab.items() if m is not None and k0 == 1 and m >= C.FAHRZEUGE_GLEICH * ziel), default=max(C.FLOTTEN))
        treffer = [(f, k) for (f, k), m in tab.items() if m is not None and f < ohne and k > 1 and m >= C.FAHRZEUGE_GLEICH * ziel]
        if treffer:
            f, k = min(treffer)
            teile.append("%s: schon %d Fahrzeuge je Brücke mit k = %d erreichen (%s), was bei fester Folge erst %d schaffen (Vergleich mit %d Fahrzeugen)"
                         % (C.BAUART_KURZ[bauart], f, k, komma(tab[(f, k)]), ohne, max(C.FLOTTEN)))
        else:
            teile.append("%s: keine kleinere Flotte erreicht mit Freiheit, was %d Fahrzeuge je Brücke bei fester Folge schaffen" % (C.BAUART_KURZ[bauart], ohne))
    gefunden = any("schon" in t for t in teile)
    return ("success" if gefunden else "info"), "%s: %s (Mittel über %d Läufe, mindestens %d %% des Vergleichswerts)." % (
        C.REGEL_NAME[regel], "; ".join(teile), len(C.MESS_SEEDS), round(100 * C.FAHRZEUGE_GLEICH))


def verdict_grenze(je: dict, regel: str):
    """Experiment 4. `je`: Bauart → ({k: Mittel über die Fahrzeugzahlen}, G als Mittel)."""
    teile = []
    for bauart, (reihe, g) in je.items():
        reihe = {k: m for k, m in reihe.items() if m is not None}
        ks = sorted(reihe)
        if len(ks) < 2:
            teile.append("%s: zu wenige Werte von k mit durchgekommenen Läufen" % C.BAUART_KURZ[bauart])
            continue
        letzter, davor = ks[-1], C.K_VERGLEICH if C.K_VERGLEICH in reihe and C.K_VERGLEICH < ks[-1] else ks[-2]
        teile.append("%s: k = %d erreicht im Mittel über die Fahrzeugzahlen %s Container je Brückenstunde, %s %% der Brückengrenze %s; gegen k = %d sind das %s %%"
                     % (C.BAUART_KURZ[bauart], letzter, komma(reihe[letzter]), komma(100 * reihe[letzter] / g, 0), komma(g), davor,
                        vorzeichen(100 * (reihe[letzter] / reihe[davor] - 1))))
    return "info", "%s: %s." % (C.REGEL_NAME[regel], "; ".join(teile))


def verdict_alle(je: dict, k: int, regel: str):
    """Experiment 5. `je`: (Bauart, Fahrzeuge) → Vergleich von (k, Regel) gegen die feste Folge."""
    deutlich = sum(v.klasse == "besser" for v in je.values())
    offen = sum(v.klasse == "unvollständig" for v in je.values())
    zusatz = " Mindestens ein Lauf ist verklemmt in %s; das zählt nicht mit." % kombinationen(offen) if offen else ""
    return (("success" if deutlich == len(je) else "info"),
            "k = %d (%s) ist in %d von %d Kombinationen deutlich besser als die feste Folge.%s" % (k, C.REGEL_NAME[regel], deutlich, len(je), zusatz))
