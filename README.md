# Freiheit in der Ladefolge: Wer darf als Nächster kommen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kai-ladefolge-demo.streamlit.app/)**

Viertes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](https://sebastianhanisch-kai-entkopplung-demo.streamlit.app/),
[Zählen oder rechnen](https://sebastianhanisch-kai-zuteilung-demo.streamlit.app/) und [Vorab auslagern](https://sebastianhanisch-kai-vorab-demo.streamlit.app/).
Beim Laden holt der Stapelkran einen Container aus dem Stapel, ein Fahrzeug bringt ihn zur Containerbrücke. Im Modell steht die **Ladefolge** der Brücke fest
(der Stauplan des Schiffs), und das nächste freie Fahrzeug bekommt immer den nächsten Container der Folge, auch wenn der Kran an dessen Block gerade Schlange hat und
andere Krane leer stehen. Die Demo prüft, was es wert ist, wenn für einen Kranauftrag einer der nächsten **k** Container gewählt werden darf, und ob es auf die
Freiheit ankommt oder auf die Regel, nach der gewählt wird.

**Alle Anlagenwerte sind angenommen. Das Modell ist nicht validiert; nichts davon ist an einem Terminal gemessen.** Die Zahlen zeigen, wie sich dieses Modell verhält.

## Warum dieses Problem

Eine feste Ladefolge ist einfach, kennt aber den Zustand des Lagers nicht: Zwei aufeinanderfolgende Container können im selben Block liegen, dessen Kran dann beide
nacheinander holen muss, während der Kran im Nachbarblock nichts tut. Mit einer Wahl unter den nächsten k Containern kann die Zuteilung solche Staus umgehen. Dafür
weicht die Reihenfolge der Zuteilung von der Ladefolge ab; wie weit, begrenzt die Obergrenze (siehe Modell). Die Demo zeigt, wie viel das im Modell bringt, wo es aufhört und was
davon an der Freiheit hängt und was an der Regel.

## Modell

Drei Brücken, sechs Blöcke mit je einem Stapelkran, je Brücke 500 Container, ein gemeinsamer Pool von Fahrzeugen; nur Laden. Anlage, Zeiten und Abläufe sind die des ersten Stücks
mit dessen Standardwerten; **vier Übergabeplätze je Block und das Auftragsfenster 4 sind fest** (eine Brücke hat höchstens 4 Container voraus bestellt). Fahrzeuge werden nach der
Zählregel zugeteilt (Brücke mit den wenigsten Containern unterwegs). Der Kran beginnt erst, wenn dem Container ein Fahrzeug zugeteilt ist (kein Vorab).

| Bauart | Übergabe am Block |
|---|---|
| ATT ohne Rahmen | Der Kran setzt direkt auf das wartende Fahrzeug |
| ATT mit Übergaberahmen | Der Kran stellt den Container auf einen Rahmen am Übergabeplatz; das Fahrzeug fährt darunter und nimmt ihn mit |
| Straddle Carrier | Der Kran stellt den Container auf den Boden des Übergabeplatzes; das Fahrzeug hebt ihn selbst auf |

**Freiheit k:** Mit k = 1 bekommt das Fahrzeug den nächsten Container der Folge (**feste Folge**; der Lauf ist bitgleich dem der ersten Stücke, `tests/test_kern_frei.py`).
Mit k > 1 darf es einer der **nächsten k noch nicht zugeteilten Container** der Brücke sein; er rückt dann an die Stelle des nächsten. Die Summe der Dauern je Brücke ändert sich nicht, nur die Reihenfolge.
**Obergrenze:** Ist der Container mit der Nummer (Stelle − k + 1) noch nicht zugeteilt, kommt er als Nächster; kein Container kommt mehr als k − 1 Stellen später als in der festen Folge.

**Wahlregeln** (bekannt ist der Zustand im Moment der Zuteilung, nicht die Dauern der Schiffsseite):

* **W1, Kürzeste Kranschlange:** der Container, dessen Block die wenigsten offenen Kranaufträge hat (plus einen, wenn der Kran dort gerade arbeitet); bei Gleichstand die kleinere Nummer.
* **W2, Nächster Block:** der Container mit der kürzesten Leerfahrt des zugeteilten Fahrzeugs; bei Gleichstand die kleinere Nummer.
* **W0, Zufall (Kontrolle):** gleich wahrscheinlich unter den k; Freiheit ohne Kenntnis des Zustands.

**Hauptmaß:** Umschlag je Brückenstunde = 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist. Als Obergrenze gilt die
Brückengrenze (39,6 / 37,8 Container je Brückenstunde ohne / mit Stillständen, Mittel über die Zufalls-Seeds): dasselbe Maß, wenn nie eine Brücke wartet. Sie hängt nicht von der Reihenfolge ab.

## Befunde (gemessen im Modell)

Mittel über 50 Zufalls-Seeds (8000 bis 8049), gepaart: Alle Werte von k und alle Regeln bekommen dieselben Container und Brückenzeiten. „Deutlich“ heißt: mindestens 2 %
Unterschied und mindestens 2 Standardfehler. Wo zwei Zahlen stehen: ohne / mit Brückenstillständen. Regel W1, 4 Übergabeplätze je Block, Auftragsfenster 4.
**Ausgangspunkt ist die feste Folge ohne jede Zustandskenntnis;** der Gewinn ist der Wert von Freiheit **und** Kenntnis der Kranlast zusammen, nicht gegenüber der heutigen Praxis.
In keinem der 22 800 vorgerechneten Läufe (456 Einstellungen × 50 Zufalls-Seeds) bleibt das Modell stehen.

**Umschlag je Brückenstunde bei fester Folge und Gewinn mit Freiheit k in Prozent**

| Bauart, Fahrzeuge je Brücke | feste Folge | k = 2 | k = 4 | k = 8 | k = 16 | k = 32 | k = 64 |
|---|---|---|---|---|---|---|---|
| Rahmen, 2 | 21,6 / 21,3 | +7,7 / +7,7 | +15,7 / +15,1 | +20,4 / +19,4 | +22,0 / +21,0 | +22,3 / +21,2 | +22,3 / +21,3 |
| Rahmen, 3 | 26,2 / 25,7 | +7,8 / +7,6 | +17,9 / +17,1 | +25,4 / +24,1 | +29,9 / +28,2 | +31,9 / +30,0 | +32,1 / +30,2 |
| Rahmen, 4 | 28,9 / 28,4 | +6,6 / +6,2 | +15,9 / +14,8 | +23,1 / +21,4 | +27,6 / +25,6 | +29,3 / +27,3 | +29,6 / +27,4 |
| Rahmen, 6 | 28,9 / 28,4 | +6,6 / +6,2 | +15,9 / +14,8 | +23,1 / +21,4 | +27,6 / +25,6 | +29,3 / +27,3 | +29,6 / +27,4 |
| Straddle, 2 | 23,0 / 22,9 | +6,8 / +7,1 | +14,3 / +14,7 | +19,0 / +19,4 | +21,2 / +21,6 | +22,1 / +22,3 | +22,3 / +22,3 |
| Straddle, 3 | 28,2 / 27,8 | +6,7 / +6,8 | +16,7 / +15,5 | +24,1 / +22,4 | +28,7 / +26,8 | +30,7 / +28,5 | +30,8 / +28,8 |
| Straddle, 4 | 28,5 / 28,0 | +7,0 / +6,6 | +16,1 / +15,0 | +23,5 / +22,1 | +28,1 / +26,2 | +30,2 / +28,1 | +30,2 / +28,2 |
| Straddle, 6 | 28,5 / 28,0 | +7,0 / +6,6 | +16,1 / +15,0 | +23,5 / +22,1 | +28,1 / +26,2 | +30,2 / +28,1 | +30,2 / +28,2 |
| ATT, 2 | 21,8 / 21,5 | +8,3 / +7,9 | +17,2 / +16,7 | +23,3 / +22,1 | +25,9 / +24,7 | +26,6 / +25,4 | +26,7 / +25,3 |
| ATT, 3 | 25,9 / 25,6 | +7,9 / +7,3 | +18,4 / +17,4 | +26,4 / +24,7 | +31,5 / +29,6 | +33,8 / +31,4 | +34,1 / +31,8 |
| ATT, 4 | 28,5 / 27,9 | +6,1 / +6,2 | +15,4 / +14,9 | +23,1 / +22,3 | +28,1 / +26,8 | +30,4 / +28,7 | +30,3 / +28,8 |
| ATT, 6 | 28,5 / 27,9 | +6,1 / +6,4 | +15,5 / +14,8 | +23,2 / +22,2 | +28,2 / +26,8 | +30,3 / +28,6 | +30,5 / +28,9 |

* **Freiheit mit der Regel „Kürzeste Kranschlange“ liegt in allen 24 Einstellungen** (3 Bauarten × 4 Fahrzeugzahlen × ohne/mit Stillständen) deutlich über der festen Folge. Jeder einzelne Wert der Tabelle ist deutlich.
  Mit dem besten k je Einstellung (auf denselben Zufalls-Seeds gewählt; bester Wert je Einstellung bei k = 32 oder 64): im Mittel +28,2 %, am wenigsten +21,3 %, am meisten +34,1 %.
* **Der Gewinn ist bei 3 Fahrzeugen am größten und bei 2 am kleinsten.** Gewinn bei W1 und k = 8 im Mittel über Bauarten und Stillstände: 2 Fahrzeuge +20,6 %, 3 Fahrzeuge +24,5 %, 4 Fahrzeuge +22,6 %, 6 Fahrzeuge +22,6 %.
  Vor der Messung war erwartet worden, dass er bei vielen Fahrzeugen größer ist; das trat nicht ein (Gewinn bei 4 und 6 Fahrzeugen (+22,6 %) und bei 2 und 3 (+22,6 %)). Warum 3 Fahrzeuge am meisten gewinnen, ist nicht untersucht.
  Mit W1 liegen 4 und 6 Fahrzeuge je Brücke gleichauf (Tabelle); das Auftragsfenster erlaubt höchstens 4 Container gleichzeitig.

**Zählt die Freiheit oder die Regel?** Gewinn gegen die feste Folge bei k = 8, Mittel über die 8 Einstellungen je Bauart (4 Fahrzeugzahlen × ohne/mit Stillständen):

| Bauart | Zufall (W0) | Nächster Block (W2) | Kürzeste Kranschlange (W1) |
|---|---|---|---|
| Rahmen | −0,3 % (0 von 8 deutlich) | +0,2 % (2 von 8 deutlich) | +22,3 % (8 von 8 deutlich) |
| Straddle | −0,1 % (0 von 8 deutlich) | +3,3 % (8 von 8 deutlich) | +22,0 % (8 von 8 deutlich) |
| ATT | −0,3 % (0 von 8 deutlich) | +0,2 % (2 von 8 deutlich) | +23,4 % (8 von 8 deutlich) |

* **Freiheit allein bringt nichts, solange die Blöcke unabhängig gezogen sind** (Modellannahme: dann kann eine Wahl ohne Blick auf den Zustand den Mittelwert nicht ändern). Die Zufallswahl liegt bei k = 2, 4, 8 und 64 im Mittel bei +0,1 %, ±0,0 %, −0,3 % und +0,1 % gegen die feste Folge, in keiner der 24 Einstellungen deutlich (deutlich heißt mindestens 2 % und 2 Standardfehler; bei k = 8 und k = 32 liegt sie in je 3 Einstellungen „etwas schlechter“, unter 2 %). Die Wahl nach dem Kranzustand macht den Unterschied.
* **Die kurze Leerfahrt allein hilft nicht verlässlich:** Bei k = 4 liegt W1 im Mittel über alle 24 Einstellungen bei +15,9 %, W2 bei +0,9 %. Beim Straddle Carrier, bei dem das Fahrzeug den Container vom Boden selbst aufnimmt, ist W2 mit +3,3 % bei k = 8 in allen 8 Einstellungen deutlich, aber weit unter W1 (+22,0 %). Bei Rahmen und ATT ohne Rahmen streut W2 bei k = 8 je Einstellung von −1,2 % bis +3,4 %, und bei großem k schadet es: mit k = 16, 32 und 64 ist W2 in 3, 5 und 8 von 24 Einstellungen deutlich schlechter als die feste Folge.

**Spart Freiheit Fahrzeuge?** Schwelle: mindestens 99 % des Umschlags mit 6 Fahrzeugen je Brücke bei fester Folge (Mittel über ohne/mit Stillständen):

* Rahmen: mit 6 Fahrzeugen je Brücke und fester Folge 28,67; ohne Freiheit genügen 4 Fahrzeuge je Brücke, mit k = 2 / 4 / 8 genügen 4 / 3 / 3
* Straddle: mit 6 Fahrzeugen je Brücke und fester Folge 28,21; ohne Freiheit genügen 3 Fahrzeuge je Brücke, mit k = 2 / 4 / 8 genügen 3 / 3 / 3
* ATT: mit 6 Fahrzeugen je Brücke und fester Folge 28,21; ohne Freiheit genügen 4 Fahrzeuge je Brücke, mit k = 2 / 4 / 8 genügen 4 / 3 / 3

Freiheit spart bei Rahmen und ATT ohne Rahmen ein Fahrzeug je Brücke, beim Straddle nicht (3 genügen schon ohne Freiheit).

**Wo hört es auf?** Umschlag als Anteil der Brückengrenze, Mittel über die Fahrzeugzahlen und beide Stillstandsstufen (Spalten: feste Folge, k = 2, 4, 8, 16, 32, 64):

| Bauart | feste Folge | k = 2 | k = 4 | k = 8 | k = 16 | k = 32 | k = 64 |
|---|---|---|---|---|---|---|---|
| Rahmen | 68 % | 72 % | 78 % | 83 % | 85 % | 86 % | 87 % |
| Straddle | 69 % | 74 % | 80 % | 85 % | 87 % | 89 % | 89 % |
| ATT | 67 % | 72 % | 78 % | 83 % | 86 % | 87 % | 87 % |

Gewinn gegen die feste Folge (Spalten: k = 2, 4, 8, 16, 32, 64):

| | k = 2 | k = 4 | k = 8 | k = 16 | k = 32 | k = 64 |
|---|---|---|---|---|---|---|
| W1, Mittel über 24 Einstellungen | +7,0 % | +15,9 % | +22,6 % | +26,5 % | +28,1 % | +28,2 % |

Der Gewinn wächst mit k, aber zwischen k = 32 und k = 64 kaum noch. Ein k von 64 heißt, dass jeder Container um bis zu 63 Stellen vorgezogen werden darf (bei 500 Containern je Brücke); das entspricht keinem Stauplan und zeigt nur, wo der Gewinn aufhört.

**Was sich am Block ändert** (Rahmen, 4 Fahrzeuge je Brücke, ohne Stillstände, W1):

| Freiheit k | Wartezeit eines Kranauftrags | Wartezeit des Fahrzeugs am Block | Zuteilungen, bei denen nicht der kleinste noch offene Container gewählt wurde |
|---|---|---|---|
| feste Folge | 108 s | 213 s | 0 % |
| 2 | 89 s | 194 s | 26 % |
| 4 | 61 s | 165 s | 45 % |
| 8 | 39 s | 144 s | 56 % |
| 16 | 26 s | 131 s | 63 % |
| 32 | 21 s | 126 s | 65 % |
| 64 | 21 s | 126 s | 66 % |

Das passt dazu, dass die Kranaufträge besser auf die Krane verteilt werden: Die Wartezeit eines Kranauftrags (von der Zuteilung bis zum Beginn des Krans) sinkt. Gezeigt ist das nur für diese eine Einstellung; die Verteilung der Aufträge auf die Blöcke ist nicht gemessen.

## Zahl → Test

| Aussage | Test in `tests/test_claims.py` |
|---|---|
| Brückengrenze, keine verklemmten Läufe | `test_grenze`, `test_alle_laeufe_beendet` |
| Tabelle Umschlag und Gewinn | `test_tabelle_gewinn`, `test_bestes_k_in_allen_einstellungen` |
| Fahrzeugzahl ohne klaren Einfluss | `test_fahrzeugzahl_und_gewinn` |
| Freiheit oder Regel, Zufallswahl | `test_freiheit_oder_regel`, `test_zufallsregel` |
| Fahrzeuge sparen | `test_fahrzeuge_sparen` |
| Wo hört es auf, was sich am Block ändert | `test_wo_es_aufhoert`, `test_am_block` |
| Texte der Schnellstart-Knöpfe | `test_preset_hilfen` |

Die Tests lesen die vorgerechneten Werte (`precomputed.json`); `tests/test_precomputed.py` rechnet eine Auswahl davon neu und vergleicht.

## Ehrliche Grenzen

| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| Keine Betriebsdaten: Zeiten, Wege und Häufigkeiten sind angenommen | Keine Aussage darüber, was ein bestimmtes Terminal leistet. In der (KI-gestützten) Recherche zu dieser Demo ist keine Quelle aufgetaucht, die die Wirkung einer freien Ladefolge in dieser Anlage misst; eine Arbeit mit einer Zahl für eine andere Anlage und Regel wurde nicht an der Quelle gelesen und nicht benutzt |
| Der Ausgangspunkt ist einfach: die feste Folge, ohne dass die Zuteilung den Zustand der Krane ansieht | Der Gewinn ist der Wert von Freiheit **und** Kenntnis der Kranlast zusammen. Ein Disponent, der den Kranzustand sieht und die Folge im Rahmen des Stauplans anpasst, tut schon etwas von dem, was W1 tut |
| Die Blöcke der Container sind zufällig gezogen (je Container unabhängig, gleich wahrscheinlich) | Ein echter Stauplan hat Struktur; wie viel vom Gewinn dort bleibt, ist nicht untersucht |
| Die Obergrenze ist angenommen: kein Container kommt mehr als k − 1 Stellen später | Stabilität und Gewichtsverteilung des Schiffs sind nicht modelliert; große k (bis 64) entsprechen keinem Stauplan |
| Die Wahl sieht nur den Zustand im Moment der Zuteilung | Keine Vorausschau, kein Optimieren über mehrere Zuteilungen |
| Kein Vorab-Auslagern | Ob sich Freiheit und Vorab (drittes Stück) addieren oder überdecken, ist nicht gemessen |
| Nur Laden, feste Anlage: 3 Brücken, 6 Blöcke, 4 Übergabeplätze, Auftragsfenster 4 | Ob der Gewinn in größeren Anlagen größer oder kleiner ist, ist nicht untersucht. In der Vormessung (Seeds 5000 bis 5029, liegt nicht in diesem Repo) ergab sich mit 8 statt 4 Plätzen exakt derselbe Umschlag in allen 2 160 verglichenen Läufen; auf den Zufalls-Seeds 8000 bis 8049 (nur W1, k = 1 und k = 8, alle 24 Einstellungen, 2 400 Läufe-Paare) war er in 2 399 Paaren gleich und im letzten um weniger als 0,01 % verschieden |
| Regeln fest: Fahrzeuge nach Zählen, Stapelkran nimmt den am längsten wartenden Auftrag | Andere Regeln sind mit Freiheit nicht untersucht |
| Kein Verkehr, keine Navigation | Nur ein pauschaler Zeitfaktor |
| Keine Verklemmung gefunden, bewiesen ist nichts | Siehe Verklemmungssuche unter Verifikation; Auftragsfenster über der Zahl der Übergabeplätze verklemmen schon im Kern (drittes Stück) |
| Keine Landseite, kein anderer Kranauftrag: Der Kran hat beim Laden nur diese Aufträge | Mit anderer Kranarbeit kann der Gewinn kleiner ausfallen |

## Verifikation

* **Gleich dem Kern bei k = 1:** Mit k = 1 entstehen dieselben Protokollsätze wie im Kern (`tests/test_kern_frei.py`, `tests/test_auswertung.py`).
* **Protokollprüfer** (`tk_pruefer.py`): liest nur das Ablaufprotokoll; ohne Befund für jede Bauart, jede Regel und jedes k (`tests/test_protokoll_und_draufsicht.py`).
* **Orakel** (`tests/test_oracle_kai_ladefolge.py`): Fahrzeiten; ein Handfall (eine Brücke, ein Fahrzeug); die Wahl (Kandidaten, W1, W2, Obergrenze) am Protokoll nachgerechnet; die Kennzahlen auf einem zweiten Rechenweg.
* **Zweite Umsetzung:** Vor der Übernahme wurde der Baustein mit einer zweiten, nur nach der Beschreibung gebauten Umsetzung verglichen (6 003 Läufe mit kleinen zufälligen Anlagen, 1 bis 200 Container je Brücke, k aus 1, 2, 3, 4, 8, 16 und 64, alle drei Regeln,
  darunter 735 verklemmte; Zuteilungen, Kranstarts, Fertigzeiten, Einlagerungen, Ende, Verklemmung und Folge ohne Abweichung; die zweite Umsetzung schreibt kein Ablaufprotokoll, Protokollsätze sind also nicht verglichen, und sie baut auf einer früheren, ebenfalls blind gebauten Zweitumsetzung des Kerns auf). Diese Umsetzung liegt nicht in diesem Repo. Beide sind KI-gestützt entstanden, vom selben Modell: unabhängig im Vorgehen, nicht im Urheber. Übereinstimmung heißt, dass der Code tut, was die Beschreibung sagt, nicht dass die Beschreibung einen Betrieb trifft.
  Der Vergleich deckte Lücken der Beschreibung auf (zum Beispiel, was als offener Kranauftrag zählt); sie wurden geklärt, ohne dass sich eine Zahl änderte; `ts_frei.py` wurde dabei in der Prüfung der Eingaben angepasst (Löschen nur mit k = 1, k muss eine ganze Zahl sein). Die Gleichstandsregel der Wahl (die kleinere Nummer, nicht die Stelle im umgeordneten Feld) zeigte sich
  schon beim Bau, beim Vergleich der Bauumsetzung mit der Vormessung, und wurde vor allen Messungen dieser Demo festgelegt; die Vormessung selbst benutzte noch die alte Regel (siehe Messung vorab).
* **Messung vorab und Bestätigung:** Sechs Aussagen (Freiheit hilft, größerer Gewinn bei vielen Fahrzeugen, W1 besser als W2, Grenze bei k = 8, spart Fahrzeuge, kein Stillstand) wurden vor der Messung festgelegt und zuerst auf den Zufalls-Seeds 5000 bis 5029 geprüft (Raster mit 4 und 8 Plätzen). Eine Änderung vor der ersten Messung: Die Obergrenze hielt in der ersten
  Fassung die Grenze nicht ein (eine Prüfung fand das); sie wurde ersetzt, Schwellen, Raster und Seeds blieben. Auf den hier benutzten Zufalls-Seeds 8000 bis 8049 gelten dieselben Schwellen: Der Gewinn von W1 ist in 24 von 24 Einstellungen deutlich (Schwelle 5 von 24,
  aus 9 von 48 umgerechnet), W1 liegt bei k = 4 weit über W2, und Freiheit spart Fahrzeuge. Die Zufallskontrolle, der Verlauf bis k = 64 und die Aussagen zur Fahrzeugzahl und zu W2 bei großem k sind dagegen Nachträge oder entstanden erst nach der Messung. Nicht eingetroffen: dass der Gewinn bei vielen Fahrzeugen größer ist, und dass k = 8 gegenüber k = 4 unter 1 % bringt (er wächst bis k = 32). Der Gewinn fiel in der Bestätigung höher aus als in der
  Vormessung (+22,6 % statt +20,3 % bei k = 8); das erklärt sich größtenteils durch die geänderte Gleichstandsregel (in drei Einstellungen auf den Seeds der Vormessung nachgeprüft: +1,2 bis +2,0 Prozentpunkte bei k = 8; der Einfluss der anderen Zufalls-Seeds ist nicht getrennt gemessen). Diese Messungen liegen nicht in diesem Repo und werden von den Tests nicht wiederholt.
* **Verklemmungssuche** (15 840 Läufe, 0 verklemmt; Zufalls-Seeds 9000 bis 9009, nicht die der Vormessung und nicht die der Demo; alle Bauarten, 2, 3, 4 und 6 Fahrzeuge je Brücke, 1, 2 und 4 Übergabeplätze, ohne und mit Stillständen, k bis 128, alle Regeln; liegt nicht in diesem Repo):
  keine Verklemmung, auch bei k = 1 nicht. Bewiesen ist damit nichts; das Raster hat das Auftragsfenster 4 und die Standardwerte der Zeiten.
* **Oberfläche:** AppTest (Knöpfe, Auswahlen, Adresszeile), Presets, Layout, Urteils-Texte als reine Funktionen; das Zeichenskript der Draufsicht mit Node (ohne Node übersprungen).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `lfg_constants.py` | Regler, Raster, Presets, Farben |
| `lfg_evaluation.py` | Einzellauf, Kennzahlen, Vergleiche, Urteils-Texte |
| `lfg_visualization.py` | Plotly-Abbildungen |
| `lfg_presets.py` | Permalink, Schnellstart, Zufalls-Seed |
| `lfg_pdf_export.py`, `lfg_layout.py` | PDF-Bericht, fester Kopf |
| `ts_frei.py` | Der Baustein: Freiheit in der Ladefolge als Unterklasse des Terminals |
| `ts_takt.py`, `ts_sim.py` | Ereignisschleife (SimPy) und Abläufe |
| `tk_zufall.py`, `tk_anlage.py`, `tk_regeln.py` | Zufall, Anlage und Containerdaten, Schnittstelle der Regeln |
| `tk_protokoll.py`, `tk_masse.py`, `tk_pruefer.py` | Ablaufprotokoll, Maße, Prüfer |
| `tk_szene.py`, `tk_draufsicht.html` | Draufsicht: Protokoll → Zeitleisten, Zeichnen im Browser |
| `modul_frisch.py` | Neu laden nach einem Update |
| `precomputed.json`, `generate_precomputed.py` | Vorgerechnete Läufe (456 Einstellungen × 50 Zufalls-Seeds) |
| `tools/kern_abgleich.py` | Kopie des Kerns mit der Quelle vergleichen (nur dort, wo die Quelle liegt) |
| `tests/` | siehe Verifikation |

Die `tk_`- und `ts_`-Dateien und die `test_kern_*`-Tests sind unveränderte Kopien aus der gemeinsamen Quelle der Reihe (`tests/test_kern_kopie.py`).

## Bewusst nicht umgesetzt

Löschen, Freiheit zusammen mit Vorab-Auslagern, die Obergrenze als Regler, andere Kranregeln, größere Anlagen, Verkehr und Kollisionen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Werte neu vorrechnen (auf dem Entwicklungsrechner rund 8 Minuten mit 10 Prozessen): `python generate_precomputed.py 10`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, SimPy, NumPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
