"""Shared color tokens and Plotly defaults for the DataMind interface."""

from __future__ import annotations

import plotly.graph_objects as go


PALETTE = {
    "canvas": "#F4F6F5",
    "surface": "#FFFFFF",
    "surface_alt": "#F8FAF9",
    "text": "#243238",
    "muted": "#5F6F73",
    "border": "#DCE4E1",
    "accent": "#52796F",
    "accent_dark": "#354F52",
    "accent_light": "#E7EFEB",
    "sage": "#84A98C",
    "warning": "#8A5B12",
    "danger": "#A33F3F",
}

# One restrained blue scale is shared by exploratory and assistant charts.
CHART_COLORS = ["#4263EB", "#748FFC", "#364FC7", "#A5B4FC", "#5C7CFA"]


def style_plotly_figure(figure: go.Figure) -> go.Figure:
    """Apply the standard light chart surface, typography, palette, and grids."""
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor=PALETTE["surface"],
        plot_bgcolor=PALETTE["surface"],
        font={"color": PALETTE["text"], "family": "Arial, sans-serif"},
        title_font={"color": PALETTE["accent_dark"]},
        colorway=CHART_COLORS,
    )
    figure.update_xaxes(gridcolor="#E7ECE9", zerolinecolor="#CAD5CF")
    figure.update_yaxes(gridcolor="#E7ECE9", zerolinecolor="#CAD5CF")
    return figure
