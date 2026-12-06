"""Freiheit in der Ladefolge (FREI.md): Dem Fahrzeug darf einer der nächsten k noch nicht zugeteilten Container einer Brücke zugeteilt werden.

Eine Unterklasse des Terminals aus ``ts_sim``; der Ablauf des Kerns bleibt unverändert. Mit ``k`` = 1 ist der Lauf bitgleich dem Lauf von
``ts_sim.laufe``. Gilt nur beim Laden.

Die Wahl ist eine reine Funktion des Zustands (``waehle``); getauscht wird erst, wenn die Zuteilung feststeht (``_Huelle.fahrzeug``).
"""

from dataclasses import replace

import ts_sim  # zuerst: setzt in der Quelle den Suchpfad auf die tk_-Module

import tk_anlage as an  # noqa: E402
import tk_protokoll as tp  # noqa: E402
import tk_regeln as rg  # noqa: E402
import tk_zufall as zf  # noqa: E402

FELDER = ("block", "bay", "reihe", "lage", "schiff_ms", "stillstand_ms")
ZWECK_WAHL = 8                                   # neuer Zufallsstrom (Brücke b) für die Kontrollregel W0
REGELN = ("W0", "W1", "W2")


def veraenderbar(daten):
    """Kopie der (gemeinsam zwischengespeicherten, unveränderlichen) Containerdaten mit Listen, damit getauscht werden kann."""
    return replace(daten, **{f: tuple(list(x) for x in getattr(daten, f)) for f in FELDER})


class _Huelle:
    """Das Planungsverfahren des Kerns, nach der Entscheidung F1 um die Wahl des Containers ergänzt (F1 und K1 bleiben unverändert)."""

    def __init__(self, innen, terminal):
        self.innen, self.t = innen, terminal
        self.name = innen.name

    def start(self, anlage):
        self.innen.start(anlage)

    def fahrzeug(self, lage):
        wahl = self.innen.fahrzeug(lage)
        if wahl is not None:
            v, b = wahl
            if v in self.t.freie and 0 <= b < self.t.nb and self.t.zulaessig(b):
                self.t.tausche_gewaehlten(v, b)
        return wahl

    def kran(self, lage, block, waehlbar):
        return self.innen.kran(lage, block, waehlbar)


class FreiTerminal(ts_sim.Terminal):
    """``k`` (Freiheit): Der Container einer Zuteilung ist einer der ersten k noch nicht zugeteilten (nach Nummer in der festen Folge).
    ``regel``: W1 kürzeste Kranschlange, W2 nächster Block, W0 Zufall (nur Kontrolle)."""

    def __init__(self, anlage, daten, verfahren, protokoll, k=1, regel="W1", seed=0):
        if not isinstance(k, int) or isinstance(k, bool) or k < 1:
            raise ValueError("k muss eine ganze Zahl und mindestens 1 sein")
        if regel not in REGELN:
            raise ValueError("Regel W0 (nur Kontrolle: zufällig), W1 oder W2")
        if k > 1 and not anlage.laden:
            raise ValueError("Freiheit in der Ladefolge gibt es nur beim Laden")
        self.k, self.regel, self.seed = k, regel, seed
        self.original = daten                                  # Daten in der festen Folge (Containernummer = Index)
        nb, nc = anlage.n_bruecken, anlage.n_container
        self.folge = [list(range(nc)) for _ in range(nb)]      # Stelle → Nummer des Containers in der festen Folge
        self.stelle = [list(range(nc)) for _ in range(nb)]     # Nummer → Stelle
        self.abweichungen = 0                                  # Zuteilungen, bei denen nicht der kleinste offene Container gewählt wurde
        self._vorschau = False
        self._fz = None
        self._u = {}
        if k > 1:
            super().__init__(anlage, veraenderbar(daten), _Huelle(verfahren, self), protokoll)
        else:
            super().__init__(anlage, daten, verfahren, protokoll)

    # ------------------------------------------------------------ Wahl (reine Funktion des Zustands)

    def last(self, j):
        """Last des Blocks j: offene Kranaufträge, plus 1, wenn der Stapelkran gerade arbeitet."""
        return len(self.auftraege[j]) + (1 if self.kran_frei[j] is None else 0)

    def kandidaten(self, b):
        """Die ersten k noch nicht zugeteilten Container der Brücke b, nach Nummer aufsteigend."""
        z = self.zugeteilt[b]
        return sorted(self.folge[b][z:z + self.k])

    def waehle(self, b, fz):
        """Nummer des Containers, der der Brücke b als Nächster zugeteilt würde, wenn das Fahrzeug fz (oder None) zugeteilt wird."""
        z = self.zugeteilt[b]
        kand = self.kandidaten(b)
        if len(kand) == 1 or kand[0] <= z - self.k + 1:        # nichts zu wählen, oder dieser Container darf nicht länger warten
            return kand[0]
        block = self.original.block[b]
        if self.regel == "W0":
            return kand[int(self.strom(b)[z] * len(kand))]
        if self.regel == "W1":
            return min(kand, key=lambda c: (self.last(block[c]), c))
        if fz is None:
            return kand[0]
        return min(kand, key=lambda c: (self.fahrzeiten[self.ort[fz]][self.nb + block[c]], c))

    def strom(self, b):
        if b not in self._u:
            self._u[b] = zf.gleichverteilt(zf.strom_zustand(self.seed, ZWECK_WAHL, b), self.nc).tolist()
        return self._u[b]

    # ------------------------------------------------------------ Einbindung in den Kern

    def tausche_gewaehlten(self, fz, b):
        """Der gewählte Container kommt an die Stelle der nächsten Zuteilung; alle seine Eigenschaften wandern mit."""
        z = self.zugeteilt[b]
        c = self.waehle(b, fz)
        if c != min(self.folge[b][z:z + self.k]):
            self.abweichungen += 1
        s = self.stelle[b][c]
        if s == z:
            return
        for f in FELDER:
            x = getattr(self.d, f)[b]
            x[z], x[s] = x[s], x[z]
        d = self.folge[b][z]
        self.folge[b][z], self.folge[b][s] = c, d
        self.stelle[b][c], self.stelle[b][d] = z, s

    def naechster_block(self, b):
        """Nur für die Lage vor einer Zuteilung: Block des Containers, den die Wahl für das längst freie Fahrzeug träfe."""
        if self._vorschau:
            return self.original.block[b][self.waehle(b, self._fz)]
        return super().naechster_block(b)

    def lage(self):
        if self.k == 1:
            return super().lage()
        self._fz = min(self.freie, key=lambda v: (self.freie[v][0], v)) if self.freie else None
        self._vorschau = True
        try:
            return super().lage()
        finally:
            self._vorschau = False


def laufe(anlage, seed, k=1, regel="W1", protokoll=False, daten=None):
    """Ein Lauf mit F1 und K1; Ergebnis wie ``ts_sim.laufe``, dazu das Terminal (Zählungen, ``folge`` je Brücke)."""
    if daten is None:
        daten = an.zieh_daten(anlage, seed)
    verfahren = rg.Einfach()
    verfahren.start(anlage)
    t = FreiTerminal(anlage, daten, verfahren, protokoll, k, regel, seed)
    verklemmt, grund = t.laufe()
    erg = ts_sim.Ergebnis(anlage, seed, t.fertig, t.zuteilungen, t.kranstarts, t.eingelagert, t.takt.jetzt, verklemmt, grund,
                          tp.kopf(anlage, t.d) if protokoll else None, t.saetze)
    return erg, t
