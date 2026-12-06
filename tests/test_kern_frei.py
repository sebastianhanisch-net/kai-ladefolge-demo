"""Tests des Bausteins Freiheit in der Ladefolge (ts_frei.py, FREI.md).

Aufruf:  python -B -m pytest -p no:cacheprovider test_ts_frei.py
Die Tests stehen in der Quelle (kern_simpy/tests) und in jeder Demo, die den Baustein benutzt (tests/test_kern_frei.py).
"""

import itertools
import pathlib
import sys
from dataclasses import replace

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
import ts_frei  # noqa: E402
import ts_sim  # noqa: E402  (setzt in der Quelle den Suchpfad auf die tk_-Module)

import tk_anlage as an  # noqa: E402
import tk_pruefer  # noqa: E402
import tk_regeln as rg  # noqa: E402
import tk_zufall as zf  # noqa: E402

VARIANTEN = ("ATT", "RAHMEN", "STRADDLE")
NAMEN = ("fertig", "zuteilungen", "kranstarts", "saetze", "ende", "verklemmt")


def anlage(variante="RAHMEN", fz=3, plaetze=4, still=False, nc=60, **kw):
    return an.Anlage(n_fahrzeuge=3 * fz, variante=variante, betrieb="laden", stillstand=still, plaetze_block=plaetze, n_container=nc, **kw)


# ------------------------------------------------------------------ k = 1 ist der Kern

@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("fz, plaetze, still", [(2, 4, False), (3, 8, True), (6, 4, False), (4, 2, True)])
def test_k1_ist_der_kern(variante, fz, plaetze, still):
    a = anlage(variante, fz, plaetze, still)
    for seed in (5000, 5001):
        alt = ts_sim.laufe(a, seed, rg.Einfach(), protokoll=True)
        for regel in ts_frei.REGELN:
            neu, t = ts_frei.laufe(a, seed, k=1, regel=regel, protokoll=True)
            for name in NAMEN:
                assert getattr(neu, name) == getattr(alt, name), (regel, name)
            assert t.abweichungen == 0 and t.folge[0] == list(range(a.n_container))


# ------------------------------------------------------------------ Zähler am Ergebnis, ohne die Wahlregel zu benutzen

@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("k, regel", list(itertools.product((2, 4, 8, 64), ts_frei.REGELN)))
def test_zaehler_und_pruefer(variante, k, regel):
    a = anlage(variante, 3, 4, True)
    for seed in (5000, 5001):
        original = an.zieh_daten(a, seed)
        erg, t = ts_frei.laufe(a, seed, k=k, regel=regel, protokoll=True)
        assert not erg.verklemmt
        for b in range(a.n_bruecken):
            folge = t.folge[b]
            assert sorted(folge) == list(range(a.n_container))                           # jeder Container genau einmal
            for z, c in enumerate(folge):
                assert abs(c - z) <= k - 1                                               # Obergrenze
                assert c in sorted(set(range(a.n_container)) - set(folge[:z]))[:k]       # einer der ersten k noch nicht zugeteilten
                for f in ts_frei.FELDER:                                                 # Eigenschaften wandern mit
                    assert getattr(t.d, f)[b][z] == getattr(original, f)[b][c]
                assert t.stelle[b][c] == z
        for _, j, b, m in erg.kranstarts:
            assert original.block[b][t.folge[b][m]] == j
        assert len(erg.fertig) == a.n_bruecken * a.n_container
        assert not tk_pruefer.pruefe(erg.kopf, erg.saetze)


def test_summe_der_dauern_je_bruecke_aendert_sich_nicht():
    a = anlage("RAHMEN", 3, 4, True)
    original = an.zieh_daten(a, 5002)
    _, t = ts_frei.laufe(a, 5002, k=8, regel="W1")
    for b in range(a.n_bruecken):
        assert sum(t.d.schiff_ms[b]) == sum(original.schiff_ms[b])


def test_freiheit_aendert_etwas():
    a = anlage("RAHMEN", 4, 4)
    _, t = ts_frei.laufe(a, 5000, k=8, regel="W1")
    assert t.abweichungen > 0


@pytest.mark.parametrize("variante", VARIANTEN)
def test_szene_baut_mit_vorgezogenen_containern(variante):
    """Die Draufsicht kennt Container nur als Stelle der Zuteilung (Protokollkopf mit den umgeordneten Daten): sie baut ohne Fehler und
    zeigt in ihrem Fenster dieselben Brücken- und Fahrzeugabschnitte wie bei der Folge ohne Freiheit (gleiche Anlage, gleiche Zahlen der Geräte)."""
    import tk_szene
    a = anlage(variante, 3, 4, False)
    erg, t = ts_frei.laufe(a, 5000, k=8, regel="W1", protokoll=True)
    assert t.abweichungen > 0
    s = tk_szene.szene(erg.kopf, erg.saetze)
    ref = tk_szene.szene(*(lambda e: (e.kopf, e.saetze))(ts_sim.laufe(a, 5000, rg.Einfach(), protokoll=True)))
    assert set(s) == set(ref)
    assert s["kopf"] == ref["kopf"]


# ------------------------------------------------------------------ Handfall der Wahl

def handfall(regel, k=2):
    """Eine Brücke, zwei Fahrzeuge (Fahrzeug 0 an Block 0, Fahrzeug 1 an Block 1), Blöcke der Container 0, 0, 5, 3, 4, 2."""
    a = an.Anlage(n_fahrzeuge=2, variante="RAHMEN", betrieb="laden", n_bruecken=1, n_container=6, plaetze_block=4)
    d = replace(an.zieh_daten(a, 5000), block=((0, 0, 5, 3, 4, 2),))
    return a, d, ts_frei.laufe(a, 5000, k=k, regel=regel, daten=d)


def test_handfall_w1_waehlt_den_freien_block():
    """Beim zweiten Fahrzeug stehen Container 1 (Block 0) und 2 (Block 5) zur Wahl. Block 0 hat einen beschäftigten Kran (Last 1), Block 5 nichts."""
    a, d, (erg, t) = handfall("W1")
    assert not erg.verklemmt
    assert t.folge[0][:2] == [0, 2]
    zweiter = next(x for x in erg.kranstarts if x[3] == 1)
    assert zweiter[1] == 5


def test_handfall_w2_waehlt_den_naechsten_block():
    """Fahrzeug 1 steht an Block 1; Block 0 liegt näher als Block 5 (Fahrzeit über die Matrix)."""
    a, d, (erg, t) = handfall("W2")
    fz = an.fahrzeiten(a.n_bruecken, a.n_bloecke, a.behinderung, a.fahrt_null)
    assert fz[a.n_bruecken + 1][a.n_bruecken + 0] < fz[a.n_bruecken + 1][a.n_bruecken + 5]
    assert t.folge[0][:2] == [0, 1]


def test_gleichstand_der_last_gilt_der_kleineren_nummer():
    """Alle sechs Container im selben Block: nichts zu unterscheiden, es bleibt die feste Folge (Gleichstand → kleinere Nummer)."""
    a = an.Anlage(n_fahrzeuge=2, variante="RAHMEN", betrieb="laden", n_bruecken=1, n_container=6, plaetze_block=4)
    d = replace(an.zieh_daten(a, 5000), block=((3,) * 6,))
    for regel in ("W1", "W2"):
        _, t = ts_frei.laufe(a, 5000, k=4, regel=regel, daten=d)
        assert t.folge[0] == list(range(6)) and t.abweichungen == 0


def test_obergrenze_zwingt_den_alten_container():
    """k = 2: Der Container mit der Nummer z − k + 1 darf nicht länger warten. Block 0 bleibt belastet, Block 5 frei: W1 zöge immer vor,
    die Folge verschiebt dennoch keinen Container um mehr als eine Stelle."""
    a, d, (erg, t) = handfall("W1", k=2)
    assert all(abs(c - z) <= 1 for z, c in enumerate(t.folge[0]))


# ------------------------------------------------------------------ Zufallsregel W0 (Kontrolle), portabel

def test_w0_nutzt_den_strom_zweck_8():
    a = an.Anlage(n_fahrzeuge=2, variante="RAHMEN", betrieb="laden", n_bruecken=1, n_container=6, plaetze_block=4)
    u = zf.gleichverteilt(zf.strom_zustand(7, 8, 0), 6).tolist()
    _, t = ts_frei.laufe(a, 7, k=3, regel="W0")
    offen = [0, 1, 2, 3, 4, 5]
    for z in range(6):
        kand = offen[:3]
        erwartet = kand[0] if kand[0] <= z - 3 + 1 else kand[int(u[z] * len(kand))]
        assert t.folge[0][z] == erwartet, z
        offen.remove(erwartet)


def test_w0_aendert_im_mittel_nichts():
    """Zufall ohne Kenntnis des Zustands: Die Blöcke sind unabhängig gezogen, die Wahl ändert den Mittelwert nicht (Streuung der Einzelläufe)."""
    a = anlage("RAHMEN", 4, 4)
    seeds = range(5000, 5010)
    eins = [ts_frei.laufe(a, s, k=1)[0].ende for s in seeds]
    w0 = [ts_frei.laufe(a, s, k=8, regel="W0")[0].ende for s in seeds]
    w1 = [ts_frei.laufe(a, s, k=8, regel="W1")[0].ende for s in seeds]
    m1, m0, mw = sum(eins) / 10, sum(w0) / 10, sum(w1) / 10
    assert abs(m0 - m1) / m1 < 0.03
    assert mw < 0.95 * m1                      # die Wahl nach der Kranschlange verkürzt den Lauf deutlich


# ------------------------------------------------------------------ Grenzfälle und Eingaben

@pytest.mark.parametrize("variante", VARIANTEN)
def test_ein_block_nichts_zu_waehlen(variante):
    a = anlage(variante, 3, 4, False, n_bloecke=1)
    for seed in (5000, 5001):
        alt = ts_sim.laufe(a, seed, rg.Einfach(), protokoll=True)
        for k, regel in itertools.product((2, 8), ("W1", "W2")):
            neu, t = ts_frei.laufe(a, seed, k=k, regel=regel, protokoll=True)
            assert t.abweichungen == 0
            for name in NAMEN:
                assert getattr(neu, name) == getattr(alt, name)


def test_k_groesser_als_die_folge():
    a = anlage("RAHMEN", 2, 4, nc=5)
    erg, t = ts_frei.laufe(a, 5000, k=64, regel="W1", protokoll=True)
    assert not erg.verklemmt and sorted(t.folge[0]) == list(range(5))
    assert not tk_pruefer.pruefe(erg.kopf, erg.saetze)


def test_falsche_eingaben():
    a = anlage()
    with pytest.raises(ValueError):
        ts_frei.laufe(a, 5000, k=0)
    with pytest.raises(ValueError):
        ts_frei.laufe(a, 5000, k=2, regel="W9")
    with pytest.raises(ValueError):
        ts_frei.laufe(an.Anlage(n_fahrzeuge=6, betrieb="loeschen", n_container=10), 5000, k=2)
    for schlecht in (True, 2.0, "2"):
        with pytest.raises(ValueError):
            ts_frei.laufe(a, 5000, k=schlecht)
    with pytest.raises(ValueError):
        ts_frei.laufe(an.Anlage(n_fahrzeuge=6, betrieb="loeschen", n_container=10), 5000, k=1, regel="W9")


def test_loeschen_mit_k1_ist_der_kern():
    l = an.Anlage(n_fahrzeuge=6, betrieb="loeschen", n_container=20)
    alt = ts_sim.laufe(l, 5000, rg.Einfach(), protokoll=True)
    neu, _ = ts_frei.laufe(l, 5000, k=1, protokoll=True)
    for name in NAMEN:
        assert getattr(neu, name) == getattr(alt, name)


def test_daten_des_zwischenspeichers_bleiben_unveraendert():
    a = anlage("RAHMEN", 3, 4)
    vorher = an.zieh_daten(a, 5000)
    ts_frei.laufe(a, 5000, k=8, regel="W1")
    nachher = an.zieh_daten(a, 5000)
    assert vorher == nachher and nachher.block == an.zieh_daten(a, 5000).block
