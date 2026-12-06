"""Jede Zahl der README und der Knopftexte aus den vorgerechneten Werten neu gebildet.

Die Tabellenzeilen werden aus den Werten zusammengesetzt und müssen wörtlich in der README stehen. `zeilen()` gibt sie zum Einfügen in die README aus:
python tests/test_claims.py
"""

import itertools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lfg_constants as C  # noqa: E402
import lfg_evaluation as ev  # noqa: E402

PFAD = Path(__file__).resolve().parent.parent / "README.md"
BEIDE = (False, True)
NAME = C.BAUART_KURZ
EINST = list(itertools.product(C.BAUARTEN, C.FLOTTEN, BEIDE))


def readme() -> str:
    return " ".join(PFAD.read_text(encoding="utf-8").split())


def m(d, bauart, fz, still=False, k=1, regel="W1", feld="ganz"):
    return ev.mittel(ev.beendet(ev.werte(d, bauart, fz, still, k, regel, feld)))


def gew(d, bauart, fz, still, k, regel="W1"):
    return ev.gewinn(d, bauart, fz, still, k, regel)


def bestes_k(d, bauart, fz, still, regel="W1"):
    return max(C.KS_FREI, key=lambda k: m(d, bauart, fz, still, k, regel))


# ------------------------------------------------------------------ die Zeilen

def grenze_text(d):
    g = [ev.mittel(ev.grenze(d, s)) for s in BEIDE]
    return "Brückengrenze (%s / %s Container je Brückenstunde ohne / mit Stillständen, Mittel über die Zufalls-Seeds)" % tuple(ev.komma(x) for x in g)


def zeile_gewinn(d, bauart, fz):
    ohne = " / ".join(ev.komma(m(d, bauart, fz, s)) for s in BEIDE)
    zellen = [" / ".join(ev.vorzeichen(gew(d, bauart, fz, s, k).prozent) for s in BEIDE) for k in C.KS_FREI]
    return "| %s, %d | %s | %s |" % (NAME[bauart], fz, ohne, " | ".join(zellen))


def satz_bestes_k(d):
    """Bestes k je Einstellung (auf denselben Zufalls-Seeds gewählt), Gewinn gegen die feste Folge."""
    g = [gew(d, b, f, s, bestes_k(d, b, f, s)) for b, f, s in EINST]
    assert all(v.klasse == "besser" for v in g)
    p = [v.prozent for v in g]
    ks = sorted({bestes_k(d, b, f, s) for b, f, s in EINST})
    return (len(g), "im Mittel %s %%, am wenigsten %s %%, am meisten %s %%" % (ev.vorzeichen(ev.mittel(p)), ev.vorzeichen(min(p)), ev.vorzeichen(max(p))), ks)


def satz_fahrzeuge_gewinn(d):
    teile = ["%s %%" % ev.vorzeichen(ev.mittel([gew(d, b, f, s, 8).prozent for b in C.BAUARTEN for s in BEIDE])) for f in C.FLOTTEN]
    return "Gewinn bei W1 und k = 8 im Mittel über Bauarten und Stillstände: 2 Fahrzeuge %s, 3 Fahrzeuge %s, 4 Fahrzeuge %s, 6 Fahrzeuge %s" % tuple(teile)


def zeile_regeln(d, bauart):
    zellen = []
    for regel in ("W0", "W2", "W1"):
        v = [gew(d, bauart, f, s, C.K_VERGLEICH, regel) for f in C.FLOTTEN for s in BEIDE]
        zellen.append("%s %% (%d von %d deutlich)" % (ev.vorzeichen(ev.mittel([x.prozent for x in v])), sum(x.klasse == "besser" for x in v), len(v)))
    return "| %s | %s |" % (NAME[bauart], " | ".join(zellen))


def satz_w1_w2(d):
    g1 = ev.mittel([gew(d, b, f, s, 4, "W1").prozent for b, f, s in EINST])
    g2 = ev.mittel([gew(d, b, f, s, 4, "W2").prozent for b, f, s in EINST])
    return "Bei k = 4 liegt W1 im Mittel über alle 24 Einstellungen bei %s %%, W2 bei %s %%" % (ev.vorzeichen(g1), ev.vorzeichen(g2))


def satz_zufall(d):
    teile = []
    for k in (2, 4, 8, 64):
        v = [gew(d, b, f, s, k, "W0") for b, f, s in EINST]
        assert not any(x.klasse in ("besser", "schlechter") for x in v)
        teile.append(ev.vorzeichen(ev.mittel([x.prozent for x in v])))
    return "Die Zufallswahl liegt bei k = 2, 4, 8 und 64 im Mittel bei %s %%, %s %%, %s %% und %s %% gegen die feste Folge, in keiner der 24 Einstellungen deutlich" % tuple(teile)


def satz_fahrzeuge_sparen(d, bauart):
    ziel = ev.mittel([m(d, bauart, 6, s) for s in BEIDE])

    def wert(fz, k):
        return ev.mittel([m(d, bauart, fz, s, k) for s in BEIDE])

    ohne = min(f for f in C.FLOTTEN if wert(f, 1) >= C.FAHRZEUGE_GLEICH * ziel)
    mit = {k: min(f for f in C.FLOTTEN if wert(f, k) >= C.FAHRZEUGE_GLEICH * ziel) for k in C.K_FLOTTE}
    return "%s: mit 6 Fahrzeugen je Brücke und fester Folge %s; ohne Freiheit genügen %d Fahrzeuge je Brücke, mit k = %s genügen %s" % (
        NAME[bauart], ev.komma(ziel, 2), ohne, " / ".join(str(k) for k in C.K_FLOTTE), " / ".join("%d" % mit[k] for k in C.K_FLOTTE)), ohne, mit


def zeile_grenze(d, bauart):
    g = [ev.mittel(ev.grenze(d, s)) for s in BEIDE]
    zellen = ["%s %%" % ev.komma(100 * ev.mittel([m(d, bauart, f, s, k) / g[int(s)] for f in C.FLOTTEN for s in BEIDE]), 0) for k in C.KS]
    return "| %s | %s |" % (NAME[bauart], " | ".join(zellen))


def zeile_gewinn_je_k(d):
    zellen = ["%s %%" % ev.vorzeichen(ev.mittel([gew(d, b, f, s, k).prozent for b, f, s in EINST])) for k in C.KS_FREI]
    return "| W1, Mittel über 24 Einstellungen | %s |" % " | ".join(zellen)


def zeile_block(d, k):
    kran, warten, abw = (m(d, "RAHMEN", 4, False, k, "W1", f) for f in ("kran", "warten", "abw"))
    return "| %s | %s s | %s s | %s %% |" % ("feste Folge" if k == 1 else str(k), ev.komma(kran, 0), ev.komma(warten, 0), ev.komma(100 * abw, 0))


def zeilen(d):
    aus = [grenze_text(d)]
    aus += [zeile_gewinn(d, b, f) for b in C.BAUARTEN for f in C.FLOTTEN]
    aus += [str(satz_bestes_k(d)), satz_fahrzeuge_gewinn(d), *[zeile_regeln(d, b) for b in C.BAUARTEN], satz_w1_w2(d), satz_zufall(d)]
    aus += [satz_fahrzeuge_sparen(d, b)[0] for b in C.BAUARTEN]
    aus += [zeile_grenze(d, b) for b in C.BAUARTEN] + [zeile_gewinn_je_k(d)] + [zeile_block(d, k) for k in C.KS]
    return aus


# ------------------------------------------------------------------ Tests

@pytest.fixture(scope="module")
def d(vorgerechnet):
    return vorgerechnet


@pytest.fixture(scope="module")
def text():
    return readme()


def test_alle_laeufe_beendet(d, text):
    assert sum(len(v["ganz"]) for v in d["laeufe"].values()) == 456 * 50 == 22_800
    assert all(ev.verklemmt(v["ganz"]) == 0 for v in d["laeufe"].values())
    assert "keinem der 22 800 vorgerechneten Läufe" in text


def test_grenze(d, text):
    assert grenze_text(d) in text


def test_tabelle_gewinn(d, text):
    for b in C.BAUARTEN:
        for f in C.FLOTTEN:
            assert zeile_gewinn(d, b, f) in text, zeile_gewinn(d, b, f)
            assert all(gew(d, b, f, s, k).klasse == "besser" for s in BEIDE for k in C.KS_FREI)    # „jeder Wert ist deutlich“
    assert "Jeder einzelne Wert der Tabelle ist deutlich" in text


def test_bestes_k_in_allen_einstellungen(d, text):
    n, satz, ks = satz_bestes_k(d)
    assert n == 24 and ks == [32, 64]
    assert "in allen 24 Einstellungen" in text and satz in text
    assert "bester Wert je Einstellung bei k = 32 oder 64" in text


def test_fahrzeugzahl_und_gewinn(d, text):
    assert satz_fahrzeuge_gewinn(d) in text
    viel = ev.mittel([gew(d, b, f, s, 8).prozent for b in C.BAUARTEN for f in (4, 6) for s in BEIDE])
    wenig = ev.mittel([gew(d, b, f, s, 8).prozent for b in C.BAUARTEN for f in (2, 3) for s in BEIDE])
    assert abs(viel - wenig) < 0.1
    je = {f: ev.mittel([gew(d, b, f, s, 8).prozent for b in C.BAUARTEN for s in BEIDE]) for f in C.FLOTTEN}
    assert max(je, key=je.get) == 3 and min(je, key=je.get) == 2
    assert "bei 3 Fahrzeugen am größten und bei 2 am kleinsten" in text
    assert "Gewinn bei 4 und 6 Fahrzeugen (%s %%) und bei 2 und 3 (%s %%)" % (ev.vorzeichen(viel), ev.vorzeichen(wenig)) in text


def test_freiheit_oder_regel(d, text):
    for b in C.BAUARTEN:
        assert zeile_regeln(d, b) in text, zeile_regeln(d, b)
    assert satz_w1_w2(d) in text
    assert satz_zufall(d) in text


def test_fahrzeuge_sparen(d, text):
    gespart = []
    for b in C.BAUARTEN:
        satz, ohne, mit = satz_fahrzeuge_sparen(d, b)
        assert satz in text, satz
        assert mit[2] <= ohne and mit[4] <= ohne and mit[8] <= ohne
        gespart.append(ohne - mit[4])
    assert gespart == [1, 0, 1]                                # Rahmen und ATT sparen ein Fahrzeug je Brücke, Straddle nicht (3 genügen schon)
    assert "spart bei Rahmen und ATT ohne Rahmen ein Fahrzeug je Brücke, beim Straddle nicht" in text


def test_wo_es_aufhoert(d, text):
    for b in C.BAUARTEN:
        assert zeile_grenze(d, b) in text, zeile_grenze(d, b)
    assert zeile_gewinn_je_k(d) in text
    mittel = [ev.mittel([gew(d, b, f, s, k).prozent for b, f, s in EINST]) for k in C.KS_FREI]
    assert mittel == sorted(mittel) and mittel[-1] - mittel[-2] < 0.5          # wächst bis k = 64 und flacht ab
    assert "zwischen k = 32 und k = 64 kaum noch" in text


def test_am_block(d, text):
    for k in C.KS:
        assert zeile_block(d, k) in text, zeile_block(d, k)


def test_zufallsregel(d):
    satz_zufall(d)


def test_w2_bei_grossem_k_schadet(d, text):
    schlechter = {k: sum(gew(d, b, f, s, k, "W2").klasse == "schlechter" for b, f, s in EINST) for k in (16, 32, 64)}
    assert schlechter == {16: 3, 32: 5, 64: 8}
    assert "mit k = 16, 32 und 64 ist W2 in 3, 5 und 8 von 24 Einstellungen deutlich schlechter" in text
    w2 = [gew(d, b, f, s, 8, "W2").prozent for b in (C.BAUARTEN[0], C.BAUARTEN[2]) for f in C.FLOTTEN for s in BEIDE]
    assert (ev.vorzeichen(min(w2)), ev.vorzeichen(max(w2))) == ("−1,2", "+3,4")
    etwas = {k: sum(gew(d, b, f, s, k, "W0").klasse == "etwas schlechter" for b, f, s in EINST) for k in (8, 32)}
    assert etwas == {8: 3, 32: 3}


def test_k_gleich_1_ist_eine_einzige_reihe(d):
    """k = 1 gibt es nur einmal (Regel W1); die Schlüssel für k > 1 haben alle drei Regeln."""
    schluessel = {k.split("|")[3:] [0] + "|" + k.split("|")[4] for k in d["laeufe"]}
    assert ("1|W1" in schluessel) and not any(s.startswith("1|") and s != "1|W1" for s in schluessel)


def test_preset_hilfen(d):
    h = C.PRESET_HELP
    ohne = m(d, "RAHMEN", 4)
    n = "Kürzeste Kranschlange"
    assert "%s gegen %s Container je Brückenstunde, %s %%" % (ev.komma(m(d, "RAHMEN", 4, False, 8)), ev.komma(ohne), ev.vorzeichen(gew(d, "RAHMEN", 4, False, 8).prozent)) in h[n]
    n = "Freiheit allein"
    v = gew(d, "RAHMEN", 4, False, 8, "W0")
    assert "Im Mittel %s gegen %s, %s %%" % (ev.komma(m(d, "RAHMEN", 4, False, 8, "W0")), ev.komma(ohne), ev.vorzeichen(v.prozent)) in h[n] and v.klasse == "offen"
    n = "Nächster Block"
    v = gew(d, "RAHMEN", 4, False, 8, "W2")
    assert "Im Mittel %s gegen %s, %s %%" % (ev.komma(m(d, "RAHMEN", 4, False, 8, "W2")), ev.komma(ohne), ev.vorzeichen(v.prozent)) in h[n]
    n = "Sehr viel Freiheit"
    v = ev.vergleich(ev.werte(d, "RAHMEN", 4, False, 64), ev.werte(d, "RAHMEN", 4, False, 8))
    assert "Im Mittel %s gegen %s, %s %%" % (ev.komma(m(d, "RAHMEN", 4, False, 64)), ev.komma(m(d, "RAHMEN", 4, False, 8)), ev.vorzeichen(v.prozent)) in h[n]
    n = "Wenige Fahrzeuge"
    assert "Im Mittel %s gegen %s, %s %%" % (ev.komma(m(d, "RAHMEN", 2, False, 8)), ev.komma(m(d, "RAHMEN", 2)), ev.vorzeichen(gew(d, "RAHMEN", 2, False, 8).prozent)) in h[n]


def test_verklemmungssuche_und_plaetze_stehen_in_der_readme(text):
    """Diese Messungen liegen nicht im Repo (Planungsordner der Reihe); die README nennt sie mit ihren Voraussetzungen."""
    assert "15 840 Läufe" in text and "0 verklemmt" in text
    assert "6 003 Läufe" in text and "ohne Abweichung" in text
    assert "mit 8 statt 4 Plätzen exakt derselbe Umschlag" in text


if __name__ == "__main__":
    for z in zeilen(ev.lade_precomputed()):
        print(z)
