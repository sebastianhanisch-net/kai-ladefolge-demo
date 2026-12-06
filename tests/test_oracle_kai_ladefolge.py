"""Orakel: Handfall, Wahlregeln am Protokoll und die Kennzahlen auf einem zweiten Rechenweg.

Alles hier ist aus der Beschreibung neu hingeschrieben (eigene Fahr- und Kranformeln, eigene Zähler allein aus dem Ablaufprotokoll,
Kennzahlen aus den Sätzen des Fahrzeugs und der Zuteilung statt aus der Auswertung der Demo); aus der Demo wird nur gelesen, was geprüft werden soll.
Die Folge der Container wird aus dem Protokollkopf neu bestimmt (jede Stelle trägt die Zufallswerte genau eines Containers), nicht aus dem Kern gelesen.
Dazu kommt außerhalb dieses Ordners ein Lauf-für-Lauf-Vergleich mit einer blind gebauten zweiten Umsetzung (README, „Wie geprüft“).
"""

import math
from math import floor, sqrt

import pytest

import lfg_constants as C
import lfg_evaluation as ev
import tk_anlage as an
import ts_frei

NB, NY = 3, 6


# ------------------------------------------------------------------ Orakel: Fahrzeiten

def _ort(i):
    """Orte 0–2: Brücken (x = 40, 120, 200 m; y = 0). Orte 3–8: Blöcke (x = 20, 60, … 220 m; y = 60 m)."""
    return (40 + 80 * i, 0) if i < NB else (20 + 40 * (i - NB), 60)


def _fahrzeit(a, b) -> int:
    """Millisekunden: Manhattan-Weg, 4 m/s, 0,5 m/s², mal 1,2."""
    d = abs(_ort(a)[0] - _ort(b)[0]) + abs(_ort(a)[1] - _ort(b)[1])
    if d == 0:
        return 0
    s = d / 4.0 + 4.0 / 0.5 if d >= 4.0 * 4.0 / 0.5 else 2.0 * math.sqrt(d / 0.5)
    return math.floor(s * 1.2 * 1000.0 + 0.5)


def test_fahrzeiten():
    kern = an.fahrzeiten(NB, NY, 1.2, False)
    assert [list(z) for z in kern] == [[_fahrzeit(a, b) for b in range(NB + NY)] for a in range(NB + NY)]
    assert _fahrzeit(0, 3) == 33_600 and _fahrzeit(3, 4) == 21_600          # von Hand: 80 m und 40 m


# ------------------------------------------------------------------ Orakel: Handfall

def _runde(s):
    return int(floor(s * 1000.0 + 0.5))


def _zeit(d, v, a):
    if d <= 0:
        return 0.0
    return d / v + v / a if d >= v * v / a else 2.0 * sqrt(d / a)


def _erwartet(n):
    """Eine Brücke, ein Block, ein Fahrzeug, alle Container bei Bay 10, Reihe 3, Lage 1, Rahmen. Ende der Übergabe je Container.

    Auftrag = 2 Kranfahrten + 2 Greifen; Fahrzeug: Fahrt 33,6 s, Aufnehmen 20 s, Übergabe 30 s (beim Rahmen setzt das Fahrzeug nicht selbst ab).
    Der Auftrag beginnt mit der Zuteilung; das Fahrzeug wird erst frei, wenn der Container übergeben ist."""
    kranfahrt = _runde(max(_zeit(10 * 6.5, 4.0, 0.4), _zeit(3 * 2.8, 1.0, 0.3)))
    greifen = _runde(_zeit(13.0, 1.2, 0.5) + 2.0 + _zeit(13.0, 0.6, 0.35))
    auftrag = 2 * kranfahrt + 2 * greifen
    fahrt = _runde(_zeit(20 + 60, 4.0, 0.5) * 1.2)
    hinten = 20_000 + fahrt + 30_000
    ergebnis, zuteilung = [], 0
    for _ in range(n):
        ergebnis.append(zuteilung + auftrag + hinten)
        zuteilung = ergebnis[-1]
    return ergebnis


@pytest.mark.parametrize("k,regel", [(1, "W1"), (4, "W1"), (4, "W2"), (4, "W0")])
def test_handfall_eine_bruecke_ein_fahrzeug(k, regel):
    """Gleiche Container, ein Block: Es gibt nichts zu unterscheiden, jede Freiheit ergibt dieselben Zeiten (W0 ausgenommen: der Zufall
    wählt auch dann, aber alle Container sind gleich)."""
    a = an.Anlage(n_fahrzeuge=1, variante=an.RAHMEN, betrieb=an.LADEN, n_bruecken=1, n_bloecke=1, n_container=5)
    d = an.Daten(block=((0,) * 5,), bay=((10,) * 5,), reihe=((3,) * 5,), lage=((1,) * 5,), schiff_ms=((60_000,) * 5,), stillstand_ms=((0,) * 5,))
    erg, _ = ts_frei.laufe(a, 1, k, regel, protokoll=True, daten=d)
    assert not erg.verklemmt
    assert [s[1] for s in erg.saetze if s[0] == "ueb_e"] == _erwartet(5)


# ------------------------------------------------------------------ Orakel: Folge und Wahlregeln am Protokoll

def _folge_aus_kopf(lauf, seed):
    """Stelle → Nummer, bestimmt durch Vergleich der Zufallswerte je Stelle (Protokollkopf) mit den gezogenen Daten in der festen Folge."""
    original = an.zieh_daten(lauf.anlage, seed)
    felder = ("block", "bay", "reihe", "lage", "schiff_ms", "stillstand_ms")
    folgen = []
    for b in range(lauf.anlage.n_bruecken):
        je = {tuple(getattr(original, f)[b][c] for f in felder): c for c in range(lauf.anlage.n_container)}
        assert len(je) == lauf.anlage.n_container, "Zufallswerte eines Containers nicht eindeutig"
        folgen.append([je[tuple(lauf.kopf[f][b][z] for f in felder)] for z in range(lauf.anlage.n_container)])
    return folgen, original


def _wahl_am_protokoll(lauf, k, regel, seed):
    """Geht das Protokoll durch, führt die Last der Blöcke und die Orte der Fahrzeuge selbst und prüft jede Zuteilung gegen die Regel. Funde als Liste."""
    a, funde = lauf.anlage, []
    folgen, original = _folge_aus_kopf(lauf, seed)
    for b, folge in enumerate(folgen):
        if sorted(folge) != list(range(a.n_container)):
            funde.append(("keine Umordnung", b))
        for z, c in enumerate(folge):
            offen = sorted(set(range(a.n_container)) - set(folge[:z]))[:k]
            if c not in offen:
                funde.append(("nicht unter den ersten k offenen", b, z, c))
            if abs(c - z) > k - 1:
                funde.append(("Obergrenze", b, z, c))
    zugeteilt = [0] * a.n_bruecken
    offene_auftraege, beschaeftigt = [0] * a.n_bloecke, [False] * a.n_bloecke
    ort = {v: NB + v % NY for v in range(a.n_fahrzeuge)}
    for s in lauf.saetze:
        art = s[0]
        if art == "ankunft":
            ort[s[2]] = s[3]
        elif art == "kran_a":
            offene_auftraege[s[2]] -= 1
            beschaeftigt[s[2]] = True
        elif art == "kran_e":
            beschaeftigt[s[2]] = False
        elif art == "zuteilung":
            v, b, z = s[2], s[3], s[4]
            if z != zugeteilt[b]:
                funde.append(("Stelle nicht der Reihe nach", b, z))
            zugeteilt[b] += 1
            folge = folgen[b]
            offen = sorted(set(range(a.n_container)) - set(folge[:z]))[:k]
            bloecke = original.block[b]
            if k > 1 and offen[0] > z - k + 1:                                    # nicht erzwungen: die Regel entscheidet
                if regel == "W1":
                    soll = min(offen, key=lambda c: (offene_auftraege[bloecke[c]] + beschaeftigt[bloecke[c]], c))
                    if folge[z] != soll:
                        funde.append(("W1 verletzt", b, z, folge[z], soll))
                elif regel == "W2":
                    soll = min(offen, key=lambda c: (_fahrzeit(ort[v], NB + bloecke[c]), c))
                    if folge[z] != soll:
                        funde.append(("W2 verletzt", b, z, folge[z], soll))
            elif k > 1 and folge[z] != offen[0]:
                funde.append(("Obergrenze nicht beachtet", b, z, folge[z]))
            if k == 1 and folge[z] != z:
                funde.append(("feste Folge verletzt", b, z))
            offene_auftraege[bloecke[folge[z]]] += 1
    return funde


@pytest.mark.parametrize("bauart", C.BAUARTEN)
@pytest.mark.parametrize("k,regel", [(1, "W1"), (2, "W1"), (4, "W1"), (8, "W1"), (64, "W1"), (2, "W2"), (8, "W2"), (64, "W2"), (8, "W0")])
def test_wahlregeln_am_protokoll(bauart, k, regel):
    a = ev.anlage(bauart, 3, True, n_container=150)
    for seed in (5000, 5001):
        lauf = ev.einzellauf(a, seed, k, regel)
        assert not lauf.verklemmt
        assert _wahl_am_protokoll(lauf, k, regel, seed) == [], (seed,)


def test_die_regel_greift_ein():
    """Ohne diese Eigenschaft wäre k nur ein Name: Mit k = 8 steht an vielen Stellen nicht der nächste Container der festen Folge."""
    a = ev.anlage(an.RAHMEN, 4, False, n_container=150)
    lauf = ev.einzellauf(a, 5000, 8, "W1")
    folgen, _ = _folge_aus_kopf(lauf, 5000)
    assert sum(c != z for folge in folgen for z, c in enumerate(folge)) > 100


def test_summe_der_dauern_je_bruecke_ist_von_k_unabhaengig():
    a = ev.anlage(an.STRADDLE, 3, True, n_container=150)
    ref = [sum(x) for x in ev.einzellauf(a, 5002, 1).kopf["schiff_ms"]]
    for k, regel in ((4, "W1"), (64, "W2")):
        assert [sum(x) for x in ev.einzellauf(a, 5002, k, regel).kopf["schiff_ms"]] == ref


# ------------------------------------------------------------------ Orakel: Kennzahlen aus den Sätzen

def _kennzahlen_zweiter_weg(lauf):
    """Mittlere Wartezeit des Fahrzeugs am Block (aus ankunft und fz_a) und eines Kranauftrags (aus zuteilung und kran_a), nur aus Sätzen."""
    a = lauf.anlage
    ankunft, beginn, letzte = {}, {}, {}
    zuteil, kran = {}, {}
    for s in lauf.saetze:
        if s[0] == "ankunft":
            letzte[s[2]] = (s[3], s[1])
        elif s[0] == "fz_a" and s[6] == "aufnehmen":
            ort, t_an = letzte[s[2]]
            assert ort == s[3] and ort >= a.n_bruecken                   # aufgenommen wird am Block, an dem das Fahrzeug eben angekommen ist
            ankunft[(s[4], s[5])], beginn[(s[4], s[5])] = t_an, s[1]
        elif s[0] == "zuteilung":
            zuteil[(s[3], s[4])] = s[1]
        elif s[0] == "kran_a":
            kran[(s[3], s[4])] = s[1]
    n = len(ankunft)
    return sum(beginn[c] - t for c, t in ankunft.items()) / n / 1000, sum(kran[c] - zuteil[c] for c in kran) / len(kran) / 1000, n


@pytest.mark.parametrize("bauart,k,regel,still", [(an.RAHMEN, 1, "W1", False), (an.RAHMEN, 8, "W1", True), (an.STRADDLE, 4, "W2", False),
                                                  (an.STRADDLE, 64, "W1", True)])
def test_kennzahlen_zweiter_weg(bauart, k, regel, still):
    a = ev.anlage(bauart, 3, still, n_container=200)
    lauf = ev.einzellauf(a, 5002, k, regel)
    warten, kran, n = _kennzahlen_zweiter_weg(lauf)
    assert n == a.n_bruecken * a.n_container
    assert lauf.werte["warten"] == pytest.approx(warten) and lauf.werte["kran"] == pytest.approx(kran)
    letzte = max(s[1] for s in lauf.saetze if s[0] == "fertig")
    assert lauf.werte["ganz"] == pytest.approx(a.n_container / (letzte / 3_600_000))


def test_mit_freiheit_wartet_der_kranauftrag_kuerzer():
    """Die Wartezeit eines Kranauftrags ist die Größe, an der die Wahl nach der Kranschlange ansetzt: Mit k = 8 liegt sie deutlich unter der bei fester Folge."""
    a = ev.anlage(an.RAHMEN, 4, False, n_container=200)
    fest = ev.einzellauf(a, 5000, 1).werte["kran"]
    frei = ev.einzellauf(a, 5000, 8, "W1").werte["kran"]
    assert frei < 0.7 * fest
