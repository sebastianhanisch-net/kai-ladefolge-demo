"""Urteils-Texte an handgesetzten Werten: Schwellen, Art und jede Zahl im Text."""

from types import SimpleNamespace

import lfg_constants as C
import lfg_evaluation as ev


def v(prozent, klasse, se=0.1):
    return ev.Vergleich(prozent, se, klasse)


def lauf(ganz, verklemmt=False, stand_ms=0):
    return SimpleNamespace(verklemmt=verklemmt, stand_ms=stand_ms, werte=None if verklemmt else {"ganz": ganz})


def test_einzel():
    assert ev.verdict_einzel("X", lauf(23.0), "Y", lauf(22.0))[1].startswith("In diesem einen Lauf schafft „X“ 1,0 Container")
    assert "„Y“ 1,5 Container je Brückenstunde mehr als „X“" in ev.verdict_einzel("X", lauf(21.0), "Y", lauf(22.5))[1]
    assert "gleichauf" in ev.verdict_einzel("X", lauf(22.01), "Y", lauf(22.0))[1]
    art, text = ev.verdict_einzel("X", lauf(0, True, 9_000_000), "Y", lauf(22.0))
    assert art == "error" and "„X“ ist in diesem Lauf verklemmt: Nach 2,5 h" in text
    assert ev.verdict_einzel("X", lauf(22.0), "Y", lauf(0, True, 3_600_000))[0] == "error"
    assert "22,0 Container" in ev.verdict_einzel("X", lauf(22.0), None, None)[1]


def test_paar():
    gleich = [30.0] * 4
    art, text = ev.verdict_paar("X", "Y", [31.0, 32.0, 31.0, 32.0], gleich)
    assert art == "success" and "„X“ liegt deutlich vor „Y“: +5,0 % (Standardfehler 1,0 Prozentpunkte)." in text and "4 Läufe" in text
    art, text = ev.verdict_paar("X", "Y", [29.0, 28.0, 29.0, 28.0], gleich)
    assert art == "warning" and "„Y“ liegt deutlich vor „X“: „X“ kommt auf −5,0 %" in text
    art, text = ev.verdict_paar("X", "Y", [30.3, 30.4, 30.3, 30.4], gleich)
    assert art == "info" and "„X“ liegt knapp vor „Y“" in text and "weniger als 2 %" in text
    art, text = ev.verdict_paar("X", "Y", [34.0, 26.0, 34.0, 26.0 + 0.4], gleich)
    assert art == "info" and "kein Unterschied zu erkennen" in text
    art, text = ev.verdict_paar("X", "Y", gleich, gleich)
    assert art == "info" and text == "In allen 4 Läufen ergeben „X“ und „Y“ denselben Umschlag."
    art, text = ev.verdict_paar("X", "Y", [None, 30.0, 30.0, 30.0], gleich)
    assert art == "warning" and "verklemmt sind „X“ in 1 von 4 Läufen" in text
    art, text = ev.verdict_paar("X", "Y", [None, 30.0, None, 30.0], [None, 30.0, 30.0, 30.0])
    assert art == "warning" and "„X“ in 2 von 4 und „Y“ in 1 von 4" in text


def test_freiheit():
    je = {(b, f): v(20.0 + f, "besser") for b in C.BAUARTEN for f in C.FLOTTEN}
    art, text = ev.verdict_freiheit(je, 8, "W1")
    assert art == "success" and "Mit k = 8 (Kürzeste Kranschlange) liegt der Umschlag in allen 12 Kombinationen" in text and "zwischen +22,0 und +26,0 %" in text
    je[("RAHMEN", 6)] = v(0.5, "etwas besser")
    art, text = ev.verdict_freiheit(je, 8, "W1")
    assert art == "info" and "in 11 von 12 Kombinationen" in text and "zwischen +0,5 und +26,0 %" in text
    unvollstaendig = {("RAHMEN", 2): ev.Vergleich(5.0, 1.0, "unvollständig", 2), ("RAHMEN", 3): v(20.0, "besser")}
    art, text = ev.verdict_freiheit(unvollstaendig, 4, "W2")
    assert art == "info" and "in 1 von 2 Kombinationen" in text and "Mindestens ein Lauf ist verklemmt in 1 Kombination" in text
    leer = {("RAHMEN", 2): ev.Vergleich(float("nan"), float("nan"), "unvollständig", 50)}
    assert ev.verdict_freiheit(leer, 4, "W1")[0] == "warning"


def test_regeln():
    je = {"W1": {(b, f): v(20.0, "besser") for b in C.BAUARTEN for f in C.FLOTTEN},
          "W2": {(b, f): v(1.0, "etwas besser") for b in C.BAUARTEN for f in C.FLOTTEN},
          "W0": {(b, f): v(0.1, "offen") for b in C.BAUARTEN for f in C.FLOTTEN}}
    art, text = ev.verdict_regeln(je, 8)
    assert art == "success" and text.startswith("Bei k = 8: Kürzeste Kranschlange in 12 von 12 Kombinationen deutlich besser als die feste Folge (+20,0 bis +20,0 %)")
    assert "Nächster Block in 0 von 12 Kombinationen deutlich besser" in text and "Zufall (Kontrolle) in 0 von 12 Kombinationen deutlich besser als die feste Folge (+0,1 bis +0,1 %)" in text
    je["W1"][("RAHMEN", 2)] = v(1.0, "etwas besser")
    assert ev.verdict_regeln(je, 8)[0] == "info" and "in 11 von 12 Kombinationen" in ev.verdict_regeln(je, 8)[1]


def test_fahrzeuge():
    je = {"RAHMEN": (30.0, {(2, 1): 25.0, (2, 4): 29.8, (3, 4): 31.0, (6, 1): 30.0}), "STRADDLE": (30.0, {(2, 4): 27.0, (3, 8): 28.0})}
    art, text = ev.verdict_fahrzeuge(je, "W1")
    assert art == "success"
    assert text.startswith("Kürzeste Kranschlange: ")
    assert "Rahmen: schon 2 Fahrzeuge je Brücke mit k = 4 erreichen (29,8), was bei fester Folge erst 6 schaffen (Vergleich mit 6 Fahrzeugen)" in text
    assert "Straddle: keine kleinere Flotte erreicht mit Freiheit, was 6 Fahrzeuge je Brücke bei fester Folge schaffen" in text and "mindestens 99 %" in text
    je["RAHMEN"][1][(4, 1)] = 29.9
    assert "was bei fester Folge erst 4 schaffen" in ev.verdict_fahrzeuge(je, "W1")[1]
    assert ev.verdict_fahrzeuge({"RAHMEN": je["STRADDLE"]}, "W1")[0] == "info"
    # Freiheit spart nichts, wenn schon bei fester Folge dieselbe Flotte reicht
    gleich = {"RAHMEN": (30.0, {(4, 1): 29.9, (4, 2): 31.0, (6, 1): 30.0})}
    art, text = ev.verdict_fahrzeuge(gleich, "W1")
    assert art == "info" and "schon" not in text and "keine kleinere Flotte erreicht mit Freiheit, was 4 Fahrzeuge je Brücke bei fester Folge schaffen" in text
    # kein Lauf beendet: kein Vergleichswert
    assert "kein Vergleichswert" in ev.verdict_fahrzeuge({"RAHMEN": (None, {(2, 4): 20.0})}, "W1")[1]


def test_grenze():
    je = {"RAHMEN": ({1: 25.0, 8: 33.0, 64: 34.0}, 40.0), "STRADDLE": ({1: 25.0, 2: 30.0}, 40.0)}
    art, text = ev.verdict_grenze(je, "W1")
    assert art == "info" and text.startswith("Kürzeste Kranschlange: ")
    assert "Rahmen: k = 64 erreicht im Mittel über die Fahrzeugzahlen 34,0 Container je Brückenstunde, 85 % der Brückengrenze 40,0; gegen k = 8 sind das +3,0 %" in text
    assert "Straddle: k = 2 erreicht im Mittel über die Fahrzeugzahlen 30,0" in text and "gegen k = 1 sind das +20,0 %" in text and text.endswith(".")
    assert "zu wenige" in ev.verdict_grenze({"RAHMEN": ({1: None, 4: 30.0}, 40.0)}, "W1")[1]


def test_alle():
    je = {("RAHMEN", 2): v(30.0, "besser"), ("RAHMEN", 3): v(0.4, "etwas besser")}
    art, text = ev.verdict_alle(je, 8, "W1")
    assert art == "info" and "k = 8 (Kürzeste Kranschlange) ist in 1 von 2 Kombinationen deutlich besser als die feste Folge." in text
    assert ev.verdict_alle({("RAHMEN", 2): v(30.0, "besser")}, 4, "W2")[0] == "success"
    assert "Mindestens ein Lauf ist verklemmt in 1 Kombination" in ev.verdict_alle({("RAHMEN", 2): ev.Vergleich(5.0, 1.0, "unvollständig", 2)}, 4, "W1")[1]


def test_grammatik():
    assert ev.kombinationen(1) == "1 Kombination" and ev.kombinationen(3) == "3 Kombinationen"
    assert ev.aufzaehlung(["a"]) == "a" and ev.aufzaehlung(["a", "b"]) == "a und b" and ev.aufzaehlung(["a", "b", "c"]) == "a, b und c"
