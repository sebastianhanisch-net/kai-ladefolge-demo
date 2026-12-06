"""Plotly-Abbildungen. Alle Achsen sind gesperrt, damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import lfg_constants as C


def _fest(fig, hoehe, x_titel=None, y_titel=None):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    if x_titel is not None:
        fig.update_xaxes(title=x_titel)
    if y_titel is not None:
        fig.update_yaxes(title=y_titel)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.06, x=0),
                      separators=", ")
    return fig


def umschlag_ueber_k(je: dict, grenze: float | None):
    """Umschlag über der Freiheit k, eine Linie je Fahrzeugzahl, ein Feld je Bauart. `je`: Bauart → {Fahrzeuge: {k: Mittel}};
    None (kein Lauf beendet) bleibt eine Lücke in der Linie."""
    fig = make_subplots(rows=1, cols=len(je), subplot_titles=[C.BAUART_NAME[b] for b in je], shared_yaxes=True)
    for spalte, (bauart, flotten) in enumerate(je.items(), 1):
        for f, reihe in flotten.items():
            fig.add_trace(go.Scatter(x=["%d" % k for k in reihe], y=list(reihe.values()), mode="lines+markers", name="%d Fahrzeuge je Brücke" % f,
                                     legendgroup=str(f), showlegend=spalte == 1, line=dict(color=C.FLOTTE_FARBE[f], width=2),
                                     hovertemplate="k = %{x}: %{y:.1f}<extra>" + "%d Fahrzeuge" % f + "</extra>"), row=1, col=spalte)
        if grenze is not None:
            fig.add_shape(type="line", x0=0, x1=1, xref="x%s domain" % (spalte if spalte > 1 else ""), y0=grenze, y1=grenze,
                          yref="y%s" % (spalte if spalte > 1 else ""), line=dict(color=C.FARBE_GRENZE, width=1, dash="dash"))
            if spalte == 1:
                fig.add_annotation(text="Brückengrenze", x=1, xref="x domain", y=grenze, yref="y", yanchor="bottom", xanchor="right", showarrow=False,
                                   font=dict(color=C.FARBE_GRENZE, size=11))
        fig.update_xaxes(type="category", title="Freiheit k (1 = feste Folge)", row=1, col=spalte)
    fig.update_yaxes(title="Container je Brückenstunde", row=1, col=1)
    werte = [w for flotten in je.values() for reihe in flotten.values() for w in reihe.values() if w is not None]
    if grenze is not None and werte:
        fig.update_yaxes(range=[min(werte) - 1, grenze * 1.03])
    return _fest(fig, 380)


def gewinn_ueber_k(je: dict):
    """Gewinn gegen die feste Folge in Prozent. `je`: Bauart → {Fahrzeuge: {k: Prozent}}."""
    fig = make_subplots(rows=1, cols=len(je), subplot_titles=[C.BAUART_NAME[b] for b in je], shared_yaxes=True)
    for spalte, (bauart, flotten) in enumerate(je.items(), 1):
        for f, reihe in flotten.items():
            fig.add_trace(go.Scatter(x=["%d" % k for k in reihe], y=list(reihe.values()), mode="lines+markers", name="%d Fahrzeuge je Brücke" % f,
                                     legendgroup=str(f), showlegend=spalte == 1, line=dict(color=C.FLOTTE_FARBE[f], width=2),
                                     hovertemplate="k = %{x}: %{y:+.1f} %<extra>" + "%d Fahrzeuge" % f + "</extra>"), row=1, col=spalte)
        fig.update_xaxes(type="category", title="Freiheit k", row=1, col=spalte)
    fig.update_yaxes(title="Gewinn gegen feste Folge (%)", row=1, col=1)
    return _fest(fig, 360)


def ladefolge(reihen: list):
    """Welcher Container (Nummer in der festen Folge) steht an welcher Stelle der Zuteilung? Ein Feld je Lauf.
    `reihen`: (Titel, Farbe, Folge der Brücke 1). Punkte auf der Diagonale: kein Eingriff."""
    fig = make_subplots(rows=1, cols=len(reihen), subplot_titles=[t for t, _, _ in reihen], shared_yaxes=True)
    for spalte, (_, farbe, folge) in enumerate(reihen, 1):
        n = len(folge)
        fig.add_trace(go.Scatter(x=[1, n], y=[1, n], mode="lines", line=dict(color=C.FARBE_GRENZE, width=1, dash="dash"), showlegend=False,
                                 hoverinfo="skip"), row=1, col=spalte)
        fig.add_trace(go.Scatter(x=list(range(1, n + 1)), y=[c + 1 for c in folge], mode="markers", marker=dict(color=farbe, size=6), showlegend=False,
                                 hovertemplate="Stelle %{x}: Container %{y} der festen Folge<extra></extra>"), row=1, col=spalte)
        fig.update_xaxes(title="Stelle der Zuteilung", row=1, col=spalte)
    fig.update_yaxes(title="Nummer in der festen Folge", row=1, col=1)
    return _fest(fig, 320)
