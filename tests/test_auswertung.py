"""Kennzahlen und Vergleiche an von Hand nachrechenbaren Fällen."""

import math
from types import SimpleNamespace

import pytest

import lfg_constants as C
import lfg_evaluation as ev
import tk_anlage as an
import tk_masse as tm
import ts_sim

H = 3_600_000


def test_hauptmass_zaehlt_bis_zur_letzten_bruecke():
    je = [[H, 2 * H], [H, 4 * H], [H, 3 * H]]
    assert ev.umschlag_ganz(je, 2) == pytest.approx(2 / 4)


def test_anlage_zaehlt_den_pool_aus_drei_bruecken():
    a = ev.anlage(an.RAHMEN, 4, True)
    assert (a.n_bruecken, a.n_fahrzeuge, a.plaetze_block, a.stillstand, a.fenster, a.n_container, a.betrieb) == (3, 12, 4, True, 4, 500, an.LADEN)


def test_normiert_und_text():
    assert ev.normiert(1, "W2") == (1, "W1") and ev.normiert(8, "W2") == (8, "W2")
    assert ev.lauf_text(1, "W0") == "Feste Folge" and ev.lauf_text(8, "W1") == "Kürzeste Kranschlange, k = 8"
    assert ev.lauf_text(4, "W2", kurz=True) == "nächster Block, k = 4"


def test_block_warten_von_hand():
    a = an.Anlage(n_fahrzeuge=6, variante=an.RAHMEN)
    nb, aufnehmen = a.n_bruecken, a.fz_aufnehmen_ms
    saetze = [
        ("zuteilung", 0, 0, 0, 0), ("platz_ein", 1000, 0, 0, 0), ("ankunft", 5000, 0, nb), ("platz_aus", 5000 + aufnehmen, 0, 0, 0),
        ("zuteilung", 30_000, 1, 1, 0), ("ankunft", 40_000, 1, nb), ("platz_ein", 45_000, 0, 1, 0), ("platz_aus", 70_000, 0, 1, 0),
    ]
    # Container 0 lag schon da und wurde sofort aufgenommen (0 s); Container 1 wurde 30 s nach der Ankunft des Fahrzeugs gehoben
    assert ev.block_warten(saetze, a) == pytest.approx(((70_000 - aufnehmen - 40_000) / 1000) / 2)
    assert ev.block_warten([("zuteilung", 0, 0, 0, 0)], a) == 0.0


def test_kran_warten_von_hand():
    a = an.Anlage(n_fahrzeuge=6, variante=an.RAHMEN)
    erg = SimpleNamespace(zuteilungen=[(0, 0, 0), (1000, 1, 0), (2000, 2, 1)], kranstarts=[(5000, 0, 0, 0), (8000, 1, 0, 1), (2500, 2, 1, 0)])
    assert ev.kran_warten(erg, a) == pytest.approx((5 + 7 + 0.5) / 3)
    assert ev.kran_warten(SimpleNamespace(zuteilungen=[], kranstarts=[]), a) == 0.0


def test_vergleich_klassen():
    basis = [100.0, 100.0, 100.0, 100.0]
    assert ev.vergleich([103.0, 103.0, 103.0, 103.0], basis).klasse == "besser"
    assert ev.vergleich([97.0, 97.0, 97.0, 97.0], basis).klasse == "schlechter"
    assert ev.vergleich([101.0, 101.0, 101.0, 101.0], basis).klasse == "etwas besser"
    assert ev.vergleich([99.0, 99.0, 99.0, 99.0], basis).klasse == "etwas schlechter"
    assert ev.vergleich(basis, basis).klasse == "offen"
    # Mittel +3 %, aber so stark schwankend, dass es unter zwei Standardfehlern bleibt
    assert ev.vergleich([120.0, 86.0, 120.0, 86.0], basis).klasse == "offen"


def test_vergleich_zahlen():
    v = ev.vergleich([11.0, 13.0], [10.0, 10.0])
    assert v.prozent == pytest.approx(20.0)
    assert v.se == pytest.approx(100 * math.sqrt(2 / 1 / 2) / 10)


def test_vergleich_mit_verklemmten_laeufen():
    v = ev.vergleich([103.0, None, 103.0, 103.0], [100.0] * 4)
    assert v.klasse == "unvollständig" and v.verworfen == 1 and not v.deutlich and v.prozent == pytest.approx(3.0)
    assert ev.gewinn_text(v, fett=True) == "+3,0 %*"
    leer = ev.vergleich([None, None], [100.0, 100.0])
    assert not leer.vergleichbar and ev.gewinn_text(leer) == "–"


def test_k1_ist_der_kern_in_der_auswertung():
    """Feste Folge: derselbe Lauf wie im Kern, Satz für Satz, auch mit gesetzter Regel."""
    for bauart in C.BAUARTEN:
        a = ev.anlage(bauart, 2, True, n_container=150)
        kern = ts_sim.laufe(a, 7, protokoll=True)
        for regel in C.REGELN:
            neu = ev.einzellauf(a, 7, 1, regel)
            assert neu.saetze == kern.saetze and neu.fertigzeiten == tm.zeiten_je_bruecke(kern.fertig, a.n_bruecken)
            assert neu.werte["abw"] == 0.0 and neu.folge == list(range(len(neu.folge)))


def test_freiheit_greift_in_der_auswertung_ein():
    a = ev.anlage(an.RAHMEN, 4, False, n_container=150)
    lauf = ev.einzellauf(a, 7, 8, "W1")
    assert not lauf.verklemmt and lauf.werte["abw"] > 0 and lauf.folge != list(range(len(lauf.folge)))
    assert len(lauf.folge) == C.FOLGE_STELLEN
    assert all(abs(c - z) <= 7 for z, c in enumerate(lauf.folge))


def test_vorzeichen():
    assert ev.vorzeichen(5.25) == "+5,2"
    assert ev.vorzeichen(-0.31) == "−0,3"
    assert ev.vorzeichen(0.04) == "±0,0"
    assert ev.vorzeichen(-0.04) == "±0,0"
    assert ev.komma(12.345) == "12,3" and ev.komma(0.987, 0) == "1"


def test_schluessel_und_zugriff():
    assert ev.schluessel("RAHMEN", 2, False) == "RAHMEN|2|0|1|W1"
    assert ev.schluessel("RAHMEN", 2, False, 1, "W2") == "RAHMEN|2|0|1|W1"                 # bei fester Folge ohne Wirkung
    assert ev.schluessel("STRADDLE", 6, True, 8, "W2") == "STRADDLE|6|1|8|W2"
    daten = {"laeufe": {"RAHMEN|2|0|8|W1": {"ganz": [1.0, None]}}}
    assert ev.vorhanden(daten, "RAHMEN", 2, False, 8, "W1") and not ev.vorhanden(daten, "RAHMEN", 2, False, 8, "W2")
    assert ev.werte(daten, "RAHMEN", 2, False, 8, "W1") == [1.0, None]
    assert ev.beendet([1.0, None, 3.0]) == [1.0, 3.0] and ev.verklemmt([1.0, None, None]) == 2 and ev.mittel([1.0, 3.0]) == 2.0
    assert ev.mittel_beendet([None, None]) is None
