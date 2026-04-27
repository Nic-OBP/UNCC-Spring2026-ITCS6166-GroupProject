"""Plotly stacked-bar visualization of the latency decomposition."""

import plotly.graph_objects as go

from sim.analytical import LatencyBreakdown

# Component order + colors (consistent across pages)
COMPONENT_ORDER = [
    "Propagation", "Serialization", "Queueing",
    "Processing", "Retransmit/HOL", "Handshake",
]
COMPONENT_COLORS = {
    "Propagation":    "#1f77b4",
    "Serialization":  "#2ca02c",
    "Queueing":       "#d62728",
    "Processing":     "#9467bd",
    "Retransmit/HOL": "#ff7f0e",
    "Handshake":      "#8c564b",
}


def stacked_bar(breakdowns: dict[str, LatencyBreakdown], log_y: bool = False) -> go.Figure:
    """Stacked-bar comparison of multiple scenarios. Keys are scenario labels."""
    labels = list(breakdowns.keys())
    fig = go.Figure()
    for component in COMPONENT_ORDER:
        values = [breakdowns[label].as_dict()[component] for label in labels]
        fig.add_trace(go.Bar(
            name=component,
            x=labels,
            y=values,
            marker_color=COMPONENT_COLORS[component],
            hovertemplate="%{x}<br>" + component + ": %{y:.2f} ms<extra></extra>",
        ))
    fig.update_layout(
        barmode="stack",
        yaxis_title="One-way latency (ms)",
        xaxis_title="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=420,
        margin=dict(l=40, r=20, t=40, b=40),
    )
    if log_y:
        fig.update_yaxes(type="log")
    return fig
