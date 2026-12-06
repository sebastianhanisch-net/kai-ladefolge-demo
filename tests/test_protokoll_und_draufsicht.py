"""Jede Bauart, jede Regel, mehrere k: Der unabhängige Protokollprüfer findet nichts, und die Draufsicht baut aus dem Protokoll eine Seite,
die ihr Skript abspielen kann."""

import shutil
import subprocess
from pathlib import Path

import pytest

import lfg_constants as C
import lfg_evaluation as ev
import tk_anlage as an
import tk_pruefer
import tk_szene

NODE = shutil.which("node")


@pytest.mark.parametrize("k,regel", [(1, "W1"), (2, "W1"), (4, "W2"), (8, "W1"), (8, "W0"), (64, "W2")])
@pytest.mark.parametrize("bauart", C.BAUARTEN)
def test_protokoll_ohne_befund(bauart, k, regel):
    a = ev.anlage(bauart, 3, True, n_container=220)
    lauf = ev.einzellauf(a, 31, k, regel)
    assert not lauf.verklemmt
    assert tk_pruefer.pruefe(lauf.kopf, lauf.saetze) == []


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("bauart,k", [(an.RAHMEN, 8), (an.STRADDLE, 1), (an.ATT, 4)])
def test_skript_der_draufsicht(tmp_path, bauart, k):
    a = an.Anlage(variante=bauart, betrieb="laden", n_fahrzeuge=6, n_container=220, stillstand=True)
    lauf = ev.einzellauf(a, 23, k)
    szene = tk_szene.szene(lauf.kopf, lauf.saetze, von=3_600_000, dauer_s=600)
    seite = tmp_path / "seite.html"
    seite.write_text(tk_szene.seite([(ev.lauf_text(k, "W1"), szene)]), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True,
                          encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
