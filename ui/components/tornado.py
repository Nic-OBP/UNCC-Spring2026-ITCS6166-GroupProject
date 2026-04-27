"""Tornado chart and Sobol-index bar plots for the sensitivity page."""

import plotly.graph_objects as go


def tornado_chart(rows: list[dict]) -> go.Figure:
    """Horizontal floating-bar chart sorted by range descending.
    Each row should have: factor, low_lat_ms, high_lat_ms, baseline_ms.
    """
    if not rows:
        return go.Figure()
    factors = [r["factor"] for r in rows][::-1]   # bottom-up for Plotly bar order
    lows = [r["min_lat_ms"] for r in rows][::-1]
    highs = [r["max_lat_ms"] for r in rows][::-1]
    baseline = rows[0]["baseline_ms"]
    bar_len = [hi - lo for lo, hi in zip(lows, highs)]
    hover = [
        f"{r['factor']}<br>{r['low_value']:.2f} -> {r['high_value']:.2f}<br>"
        f"{r['low_lat_ms']:.2f} ms -> {r['high_lat_ms']:.2f} ms"
        for r in rows
    ][::-1]

    fig = go.Figure(go.Bar(
        y=factors, x=bar_len, base=lows,
        orientation="h",
        marker=dict(color="#1f77b4"),
        hovertext=hover, hoverinfo="text",
    ))
    fig.add_vline(x=baseline, line=dict(color="#d62728", dash="dash"),
                  annotation_text=f"baseline {baseline:.1f} ms",
                  annotation_position="top right")
    fig.update_layout(
        title="Tornado: latency range when each factor sweeps low->high",
        xaxis_title="One-way latency (ms)",
        height=max(380, 40 * len(rows) + 80),
        margin=dict(l=160, r=20, t=60, b=40),
        bargap=0.25,
    )
    return fig


def sobol_chart(s1: list[float], st: list[float], names: list[str]) -> go.Figure:
    """Side-by-side bars: first-order S1 (parameter alone) vs total-order ST
    (parameter incl. interactions). The gap = interaction effects."""
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="S1 (alone)", x=names, y=s1,
        marker_color="#1f77b4",
        hovertemplate="%{x}: S1=%{y:.3f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        name="ST (incl. interactions)", x=names, y=st,
        marker_color="#ff7f0e",
        hovertemplate="%{x}: ST=%{y:.3f}<extra></extra>",
    ))
    fig.update_layout(
        barmode="group",
        title="Sobol indices: variance contribution per factor",
        yaxis_title="Sobol index (fraction of output variance)",
        height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=40, r=20, t=80, b=40),
    )
    return fig


def categorical_bar(values: dict[str, float], title: str = "") -> go.Figure:
    keys = list(values.keys())
    vals = [values[k] for k in keys]
    colors = ["#1f77b4" if v == min(vals) else "#888" for v in vals]
    fig = go.Figure(go.Bar(x=keys, y=vals, marker_color=colors,
                           hovertemplate="%{x}: %{y:.2f} ms<extra></extra>"))
    fig.update_layout(
        title=title,
        yaxis_title="One-way latency (ms)",
        height=300,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig
