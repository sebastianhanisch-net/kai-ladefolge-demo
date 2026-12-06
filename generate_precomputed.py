"""Rechnet die Werte der Experimente vor und schreibt precomputed.json.

    python generate_precomputed.py [Prozesse]

Alle drei Bauarten × 4 Fahrzeugzahlen × ohne/mit Stillstände × (feste Folge und 6 Werte von k × 3 Wahlregeln = 19 Fälle) = 456 Einstellungen;
je Einstellung 50 Zufalls-Seeds (22 800 Läufe).
"""

import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import lfg_constants as C
import lfg_evaluation as ev


def auftraege() -> list:
    """(Bauart, Fahrzeuge, Stillstand, k, Regel)."""
    aus = []
    for bauart, fz, still in itertools.product(C.BAUARTEN, C.FLOTTEN, (False, True)):
        aus.append((bauart, fz, still, 1, "W1"))
        aus += [(bauart, fz, still, k, regel) for k in C.KS_FREI for regel in C.REGELN]
    return aus


def rechne(auftrag, seeds=C.MESS_SEEDS) -> dict:
    bauart, fz, still, k, regel = auftrag
    a = ev.anlage(bauart, fz, still)
    aus = {f: [] for f in ev.FELDER}
    for seed in seeds:
        lauf = ev.einzellauf(a, seed, k, regel)
        for f in ev.FELDER:
            aus[f].append(None if lauf.verklemmt else lauf.werte[f])
    runde = {"ganz": None, "kran": 3, "warten": 3, "abw": 4}
    return {f: [None if x is None else (x if runde[f] is None else round(x, runde[f])) for x in aus[f]] for f in ev.FELDER}


def main(prozesse: int):
    """Rechnet nur, was in `precomputed.json` noch fehlt; ohne die Datei alles."""
    daten = {"seeds": list(C.MESS_SEEDS), "laeufe": {}, "grenze": {}}
    if ev.PRECOMPUTED.exists():
        daten = ev.lade_precomputed()
    alle = [a for a in auftraege() if ev.schluessel(*a) not in daten["laeufe"]]
    print("%d Aufträge zu rechnen" % len(alle), flush=True)
    t0 = time.perf_counter()
    for still in (False, True):
        a = ev.anlage(C.BAUARTEN[0], 2, still)
        daten["grenze"][str(int(still))] = [ev.grenze_ganz(a, s) for s in C.MESS_SEEDS]
    with ProcessPoolExecutor(max_workers=prozesse) as pool:
        for i, (auftrag, ergebnis) in enumerate(zip(alle, pool.map(rechne, alle)), 1):
            daten["laeufe"][ev.schluessel(*auftrag)] = ergebnis
            if i % 20 == 0:
                print("%d von %d Aufträgen, %.0f s" % (i, len(alle), time.perf_counter() - t0), flush=True)
    daten["laeufe"] = {k: daten["laeufe"][k] for k in sorted(daten["laeufe"])}
    ev.PRECOMPUTED.write_bytes((json.dumps(daten, separators=(",", ":")) + "\n").encode("utf-8"))
    print("fertig: %d Läufe, %.0f s" % (len(alle) * len(C.MESS_SEEDS), time.perf_counter() - t0), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
