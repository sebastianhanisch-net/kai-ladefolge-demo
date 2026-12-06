"""Presets und Permalink: jeder Preset-Wert liegt im Reglerbereich, jedes Preset hat einen Hilfetext, Unsinn aus der Adresszeile wird begrenzt."""

import lfg_constants as C
import lfg_presets as pr


def test_jedes_preset_ist_zulaessig_und_erklaert():
    assert list(C.PRESETS) == list(C.PRESET_HELP)
    for name in C.PRESETS:
        for key, wert in pr.preset_werte(name).items():
            assert pr.begrenzt(key, wert) == wert, (name, key)
        assert set(C.PRESETS[name]) <= set(pr.SETTING_SPECS), name
        assert C.PRESET_HELP[name], name


def test_das_erste_preset_ist_der_standard():
    erstes = next(iter(C.PRESETS))
    assert pr.preset_werte(erstes) == {k: s.default for k, s in pr.SETTING_SPECS.items()}


def test_presets_sind_verschieden():
    werte = [tuple(sorted(pr.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_begrenzen():
    assert pr.begrenzt("fahrzeuge", 5) is None
    assert pr.begrenzt("k_a", 3) is None
    assert pr.begrenzt("k_b", 128) is None
    assert pr.begrenzt("regel_a", "W9") is None
    assert pr.begrenzt("bauart", "XY") is None
    assert pr.begrenzt("seed", -3) == 0
    assert pr.begrenzt("seed", 10**9) == C.SEED_MAX
    assert pr.begrenzt("k_a", 64) == 64


def test_jedes_preset_liegt_im_vorgerechneten_raster():
    """Sonst zeigte die Seite für das Beispiel keine Mittel."""
    for name in C.PRESETS:
        w = pr.preset_werte(name)
        assert w["fahrzeuge"] in C.FLOTTEN and w["k_a"] in C.KS and w["k_b"] in C.KS, name
