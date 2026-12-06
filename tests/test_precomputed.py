"""Vorgerechnete Werte: vollständig, in sich stimmig, und eine Auswahl wird neu gerechnet."""

import math

import pytest

import generate_precomputed as gen
import lfg_constants as C
import lfg_evaluation as ev
import tk_anlage as an


def test_raster_ist_vollstaendig(vorgerechnet):
    erwartet = {ev.schluessel(*a) for a in gen.auftraege()}
    assert len(erwartet) == len(gen.auftraege()) == 456
    assert set(vorgerechnet["laeufe"]) == erwartet
    assert vorgerechnet["seeds"] == list(C.MESS_SEEDS) and len(C.MESS_SEEDS) == 50
    for name, felder in vorgerechnet["laeufe"].items():
        assert set(felder) == set(ev.FELDER), name
        assert all(len(felder[f]) == 50 for f in ev.FELDER), name
        for i in range(50):
            ende = felder["ganz"][i] is None
            assert all((felder[f][i] is None) == ende for f in ev.FELDER), (name, i)   # verklemmt: überall None
        assert all(0 < x < 100 for x in ev.beendet(felder["ganz"])), name
        assert all(x >= 0 for x in ev.beendet(felder["kran"])), name
        assert all(x >= 0 for x in ev.beendet(felder["warten"])), name
        assert all(0 <= x <= 1 for x in ev.beendet(felder["abw"])), name
        if name.split("|")[3] == "1":
            assert all(x == 0 for x in ev.beendet(felder["abw"])), name                # feste Folge: nie ein Eingriff


def test_grenze(vorgerechnet):
    for still in (False, True):
        g = ev.grenze(vorgerechnet, still)
        assert len(g) == 50 and all(x > 0 for x in g)
    # kein Lauf ist schneller als die Brückengrenze desselben Zufalls-Seeds
    for name, felder in vorgerechnet["laeufe"].items():
        g = ev.grenze(vorgerechnet, name.split("|")[2] == "1")
        assert all(x <= y + 1e-9 for x, y in zip(felder["ganz"], g) if x is not None), name


def test_summe_der_dauern_aendert_sich_nicht_g_ist_von_k_unabhaengig(vorgerechnet):
    """Die Brückengrenze hängt nur an den Dauern der Brücke: Es gibt je Stillstand genau eine Liste, keine je k."""
    assert set(vorgerechnet["grenze"]) == {"0", "1"}


def _pruefe(auftrag, erwartet: dict, index):
    neu = gen.rechne(auftrag, seeds=[C.MESS_SEEDS[i] for i in index])
    for feld, werte in neu.items():
        for i, x in zip(index, werte, strict=True):
            e = erwartet[feld][i]
            assert (x is None) == (e is None), (auftrag, feld, i)
            if x is not None:
                assert math.isclose(x, e, rel_tol=1e-9, abs_tol=2e-3), (auftrag, feld, i)


@pytest.mark.parametrize("auftrag", [
    (an.RAHMEN, 2, False, 1, "W1"), (an.RAHMEN, 4, True, 8, "W1"), (an.RAHMEN, 6, False, 64, "W1"), (an.STRADDLE, 3, False, 4, "W2"),
    (an.STRADDLE, 4, True, 16, "W0"), (an.STRADDLE, 2, False, 2, "W1"), (an.ATT, 4, False, 8, "W2"), (an.ATT, 6, True, 32, "W1"),
    (an.RAHMEN, 3, True, 2, "W0"), (an.ATT, 2, False, 1, "W1"),
])
def test_stichprobe_neu_gerechnet(vorgerechnet, auftrag):
    erwartet = vorgerechnet["laeufe"][ev.schluessel(*auftrag)]
    _pruefe(auftrag, erwartet, (0, 49))


def test_brueckengrenze_neu_gerechnet(vorgerechnet):
    for still in (False, True):
        a = ev.anlage(an.RAHMEN, 2, still)
        for i in (0, 49):
            assert ev.grenze_ganz(a, C.MESS_SEEDS[i]) == pytest.approx(ev.grenze(vorgerechnet, still)[i])
