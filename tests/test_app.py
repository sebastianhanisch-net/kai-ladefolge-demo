"""Die ganze Seite mit Streamlits AppTest: jeder Preset-Knopf, jede Auswahl, gleiche Wahl in A und B, Adresszeile."""

import os

from streamlit.testing.v1 import AppTest

import lfg_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]


def _zahl(at, name):
    return len([m for m in at.metric if m.label == name])


def test_start_zeigt_zwei_laeufe_und_alle_abschnitte():
    at = _fresh_app()
    assert _zahl(at, "Umschlag je Brückenstunde") == 2
    ueberschriften = [s.value for s in at.subheader]
    assert len([u for u in ueberschriften if u.startswith("🔬")]) == 5
    assert any(u.startswith("🚧") for u in ueberschriften)


def test_jeder_knopf():
    for index, label in enumerate([b.label for b in _fresh_app().button]):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_jede_auswahl_der_seitenleiste():
    at = _fresh_app()
    for bauart in C.BAUARTEN:
        at.sidebar.radio(key="bauart").set_value(bauart).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    at.sidebar.radio(key="bauart").set_value("STRADDLE").run(timeout=TIMEOUT)
    for fz in C.FLOTTEN:
        at.sidebar.select_slider(key="fahrzeuge").set_value(fz).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    at.sidebar.toggle(key="stillstand").set_value(True).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    for regel in C.REGELN:
        at.sidebar.radio(key="regel_a").set_value(regel).run(timeout=TIMEOUT)
        _ohne_fehler(at)
        at.sidebar.radio(key="regel_b").set_value(regel).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for k in C.KS:
        at.sidebar.select_slider(key="k_a").set_value(k).run(timeout=TIMEOUT)
        _ohne_fehler(at)
        at.sidebar.select_slider(key="k_b").set_value(k).run(timeout=TIMEOUT)
        _ohne_fehler(at)


def test_gleiche_wahl_zeigt_ein_ergebnis_und_keinen_vergleich():
    at = _fresh_app()
    at.sidebar.select_slider(key="k_b").set_value(8).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1
    assert not [r for r in at.radio if r.key == "draufsicht_lauf"]


def test_bei_fester_folge_ist_die_regel_ohne_wirkung():
    at = _fresh_app()
    at.sidebar.select_slider(key="k_a").set_value(1).run(timeout=TIMEOUT)
    at.sidebar.radio(key="regel_a").set_value("W2").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1         # A und B sind beide die feste Folge


def test_draufsicht_umschalten():
    at = _fresh_app()
    at.radio(key="draufsicht_lauf").set_value(at.radio(key="draufsicht_lauf").options[0]).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_adresszeile_setzt_die_regler_und_wird_begrenzt():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"bauart": "STRADDLE", "fz": "5", "still": "1", "ra": "W2", "ka": "16", "rb": "W0", "kb": "4", "seed": "7"}.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.radio(key="bauart").value == "STRADDLE"
    assert at.sidebar.select_slider(key="fahrzeuge").value == 4          # 5 ist keine Auswahl: Standard
    assert at.sidebar.toggle(key="stillstand").value is True
    assert at.sidebar.radio(key="regel_a").value == "W2"
    assert at.sidebar.select_slider(key="k_a").value == 16
    assert at.sidebar.radio(key="regel_b").value == "W0"
    assert at.sidebar.select_slider(key="k_b").value == 4
    assert at.sidebar.number_input(key="seed").value == 7
