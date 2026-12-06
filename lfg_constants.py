"""Konstanten: Reglerwerte, feste Anlage, Raster der vorgerechneten Werte, Messung und Presets."""

import tk_anlage as an

# Feste Anlage (nur für sie gilt die Messung)
N_BRUECKEN, N_CONTAINER = 3, 500
PLAETZE, FENSTER = 4, 4                                # Übergabeplätze je Block, Auftragsfenster (fest)

BAUARTEN = (an.RAHMEN, an.STRADDLE, an.ATT)
BAUART_NAME = {an.RAHMEN: "ATT mit Übergaberahmen", an.STRADDLE: "Straddle Carrier", an.ATT: "ATT ohne Rahmen"}
BAUART_KURZ = {an.RAHMEN: "Rahmen", an.STRADDLE: "Straddle", an.ATT: "ATT"}

FLOTTEN = (2, 3, 4, 6)                                 # Fahrzeuge je Brücke
KS = (1, 2, 4, 8, 16, 32, 64)                          # Freiheit k; 1 ist die feste Folge
KS_FREI = KS[1:]
REGELN = ("W1", "W2", "W0")                            # Reihenfolge auf der Seite
REGEL_NAME = {"W1": "Kürzeste Kranschlange", "W2": "Nächster Block", "W0": "Zufall (Kontrolle)"}
REGEL_KURZ = {"W1": "Kranschlange", "W2": "nächster Block", "W0": "Zufall"}
K_VERGLEICH = 8                                        # k im Vergleich der Regeln (Experiment 2)
K_FLOTTE = (2, 4, 8)                                   # k in „Spart es Fahrzeuge?“

# Messung
MESS_SEEDS = tuple(range(8000, 8050))
SEED_MAX, DEFAULT_SEED = 999999, 201
DEUTLICH_PROZENT, DEUTLICH_SE = 2.0, 2.0               # „deutlich“: beides erreicht
FAHRZEUGE_GLEICH = 0.99                                # „so viel wie“: mindestens 99 % des Vergleichswerts
SZENE_AB_H = 4                                         # die Draufsicht beginnt zu diesem Zeitpunkt
SZENE_VERKLEMMT_S = 1800                               # bei einem verklemmten Lauf: die letzten 30 Minuten vor dem Stand
FOLGE_STELLEN = 60                                     # das Diagramm der Ladefolge zeigt die ersten Stellen der Brücke 1

FARBE_GRENZE = "#7f7f7f"
FLOTTE_FARBE = {2: "#4c78a8", 3: "#72b7b2", 4: "#e45756", 6: "#54a24b"}
REGEL_FARBE = {"W1": "#1f7a6d", "W2": "#c4652f", "W0": "#7f7f7f"}

# Presets: Werte wie die Regler; fehlende Regler bedeuten Standard (Zahlen in den Hilfetexten: Mittel über 50 Zufalls-Seeds, tests/test_claims.py)
PRESETS = {
    "Kürzeste Kranschlange": {"regel_a": "W1", "k_a": 8, "k_b": 1},
    "Freiheit allein": {"regel_a": "W0", "k_a": 8, "k_b": 1},
    "Nächster Block": {"regel_a": "W2", "k_a": 8, "k_b": 1},
    "Sehr viel Freiheit": {"regel_a": "W1", "k_a": 64, "regel_b": "W1", "k_b": 8},
    "Wenige Fahrzeuge": {"fahrzeuge": 2, "regel_a": "W1", "k_a": 8, "k_b": 1},
}
PRESET_HELP = {
    "Kürzeste Kranschlange": "Der Standard. Jedes Fahrzeug darf unter den ersten 8 offenen Containern den wählen, dessen Block die kürzeste Kranschlange hat. "
                             "Gegen die feste Folge im Mittel über 50 Zufalls-Seeds (Rahmen, 4 Fahrzeuge, ohne Stillstände): 35,6 gegen 28,9 Container je Brückenstunde, +23,1 %.",
    "Freiheit allein": "Gleiche Freiheit (k = 8), aber der Container wird zufällig gewählt. Im Mittel 28,8 gegen 28,9, −0,3 %: ohne Blick auf den Kran bringt Freiheit im Modell nichts.",
    "Nächster Block": "Gleiche Freiheit (k = 8), gewählt wird der Container, der dem Fahrzeug am nächsten liegt. Im Mittel 28,7 gegen 28,9, −0,6 %: "
                      "die kurze Leerfahrt allein hilft nicht; erst die Kranschlange macht den Unterschied.",
    "Sehr viel Freiheit": "k = 64 gegen k = 8, beide mit der kürzesten Kranschlange. Im Mittel 37,5 gegen 35,6, +5,3 %: der Gewinn wächst weiter, flacht aber ab.",
    "Wenige Fahrzeuge": "Nur 2 Fahrzeuge je Brücke, k = 8 gegen die feste Folge. Im Mittel 26,0 gegen 21,6, +20,4 %.",
}
