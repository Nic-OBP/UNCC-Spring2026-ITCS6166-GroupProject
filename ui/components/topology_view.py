"""Plotly rendering of a NetworkX topology with link metadata on hover."""

import networkx as nx
import plotly.graph_objects as go


def topology_figure(g: nx.DiGraph, highlight_path: list[str] | None = None) -> go.Figure:
    pos = _layout(g)
    edge_traces = _edge_traces(g, pos, highlight_path)
    node_trace = _node_trace(g, pos, highlight_path)

    fig = go.Figure(data=[*edge_traces, node_trace])
    fig.update_layout(
        showlegend=False,
        height=380,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        plot_bgcolor="#fafafa",
    )
    return fig


def _layout(g: nx.DiGraph) -> dict:
    kind = g.graph.get("kind")
    if kind == "wan_backbone":
        nodes = list(g.nodes)
        n = len(nodes)
        return {node: (i / max(1, n - 1), 0.5) for i, node in enumerate(nodes)}
    if kind == "cloud":
        order = ["client", "isp_edge", "backbone1", "backbone2", "region", "server"]
        return {node: (i / (len(order) - 1), 0.5) for i, node in enumerate(order) if node in g.nodes}
    if kind == "edge_cdn":
        return {
            "client":   (0.0, 0.5),
            "isp_edge": (0.25, 0.5),
            "edge_pop": (0.5, 0.5),
            "origin":   (1.0, 0.5),
        }
    if kind == "clos":
        leaves = sorted(n for n in g.nodes if n.startswith("leaf"))
        spines = sorted(n for n in g.nodes if n.startswith("spine"))
        hosts = sorted(n for n in g.nodes if n.startswith("host"))
        pos = {}
        for i, n in enumerate(spines):
            pos[n] = (i / max(1, len(spines) - 1), 1.0)
        for i, n in enumerate(leaves):
            pos[n] = (i / max(1, len(leaves) - 1), 0.5)
        for i, n in enumerate(hosts):
            pos[n] = (i / max(1, len(hosts) - 1), 0.0)
        return pos
    return nx.spring_layout(g, seed=42)


def _edge_traces(g: nx.DiGraph, pos: dict, highlight_path: list[str] | None):
    seen = set()
    highlight_edges = set()
    if highlight_path:
        highlight_edges = {(a, b) for a, b in zip(highlight_path, highlight_path[1:])}
        highlight_edges |= {(b, a) for a, b in highlight_edges}

    traces = []
    for u, v, data in g.edges(data=True):
        key = tuple(sorted((u, v)))
        if key in seen:
            continue
        seen.add(key)
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        is_hi = (u, v) in highlight_edges
        traces.append(go.Scatter(
            x=[x0, x1, None],
            y=[y0, y1, None],
            mode="lines",
            line=dict(width=3 if is_hi else 1.2,
                      color="#d62728" if is_hi else "#888"),
            hoverinfo="text",
            text=(f"{u} ↔ {v}<br>"
                  f"{data['distance_km']:.1f} km, {data['bw_gbps']:.1f} Gbps<br>"
                  f"prop {data['prop_ms']:.2f} ms, proc {data['proc_us']:.0f} µs"),
        ))
    return traces


def _node_trace(g: nx.DiGraph, pos: dict, highlight_path: list[str] | None):
    xs, ys, texts, colors = [], [], [], []
    hi = set(highlight_path or [])
    for n in g.nodes:
        x, y = pos[n]
        xs.append(x)
        ys.append(y)
        texts.append(n)
        colors.append("#d62728" if n in hi else "#1f77b4")
    return go.Scatter(
        x=xs, y=ys,
        mode="markers+text",
        marker=dict(size=22, color=colors, line=dict(width=1.5, color="white")),
        text=texts,
        textposition="bottom center",
        hoverinfo="text",
    )
