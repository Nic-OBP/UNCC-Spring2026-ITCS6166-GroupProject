"""Flow Completion Time CDF plots."""

import numpy as np
import plotly.graph_objects as go


def fct_cdf(fct_by_label: dict[str, list[float]], log_x: bool = False) -> go.Figure:
    """fct_by_label: scenario label -> list of FCT values in ms."""
    fig = go.Figure()
    for label, fcts in fct_by_label.items():
        if not fcts:
            continue
        xs = np.sort(np.asarray(fcts, dtype=float))
        ys = np.arange(1, len(xs) + 1) / len(xs)
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines+markers", name=label,
            hovertemplate=label + "<br>FCT=%{x:.2f} ms<br>P=%{y:.3f}<extra></extra>",
        ))
    fig.update_layout(
        xaxis_title="Flow completion time (ms)" + (" — log" if log_x else ""),
        yaxis_title="CDF",
        yaxis=dict(range=[0, 1.02]),
        height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=40, r=20, t=40, b=40),
    )
    if log_x:
        fig.update_xaxes(type="log")
    return fig


def fct_summary_table(fct_by_label: dict[str, list[float]]) -> dict:
    """Return a dict suitable for st.table() showing mean/median/p99/max FCT."""
    cols = {"Scenario": [], "n flows": [], "Mean (ms)": [],
            "Median (ms)": [], "P99 (ms)": [], "Max (ms)": []}
    for label, fcts in fct_by_label.items():
        arr = np.asarray(fcts, dtype=float)
        cols["Scenario"].append(label)
        cols["n flows"].append(len(arr))
        if arr.size == 0:
            cols["Mean (ms)"].append("--")
            cols["Median (ms)"].append("--")
            cols["P99 (ms)"].append("--")
            cols["Max (ms)"].append("--")
        else:
            cols["Mean (ms)"].append(f"{arr.mean():.2f}")
            cols["Median (ms)"].append(f"{np.median(arr):.2f}")
            cols["P99 (ms)"].append(f"{np.percentile(arr, 99):.2f}")
            cols["Max (ms)"].append(f"{arr.max():.2f}")
    return cols
