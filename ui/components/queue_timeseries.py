"""Queue evolution and RTT timeseries plots."""

import plotly.graph_objects as go


def queue_evolution(history_by_label: dict[str, list[tuple[float, int]]]) -> go.Figure:
    """history_by_label: scenario label -> list of (sim_time_s, bytes_in_queue)."""
    fig = go.Figure()
    for label, hist in history_by_label.items():
        if not hist:
            continue
        xs = [t * 1000.0 for t, _ in hist]   # ms
        ys = [b / 1000.0 for _, b in hist]   # KB
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines", name=label,
            hovertemplate=label + "<br>t=%{x:.1f} ms<br>queue=%{y:.1f} KB<extra></extra>",
        ))
    fig.update_layout(
        xaxis_title="Simulation time (ms)",
        yaxis_title="Bottleneck queue (KB)",
        height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=40, r=20, t=40, b=40),
    )
    return fig


def rtt_evolution(rtt_by_label: dict[str, list[tuple[float, float]]]) -> go.Figure:
    """rtt_by_label: scenario label -> list of (started_at_s, rtt_ms)."""
    fig = go.Figure()
    for label, samples in rtt_by_label.items():
        if not samples:
            continue
        xs = [t * 1000.0 for t, _ in samples]
        ys = [r for _, r in samples]
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines", name=label,
            hovertemplate=label + "<br>t=%{x:.1f} ms<br>RTT=%{y:.2f} ms<extra></extra>",
        ))
    fig.update_layout(
        xaxis_title="Simulation time (ms)",
        yaxis_title="Smoothed RTT (ms)",
        height=320,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=40, r=20, t=40, b=40),
    )
    return fig
