"""Sandbox page: slider-driven latency decomposition + topology view."""

from dataclasses import replace

import streamlit as st

from sim.analytical import compute
from sim.scenarios import PRESETS
from sim.spec import (
    CongestionSpec,
    RoutingSpec,
    ScenarioSpec,
    TopologySpec,
    TrafficSpec,
    TransportSpec,
)
from sim.topology import builders as topo
from ui.components.latency_decomp import stacked_bar
from ui.components.topology_view import topology_figure

st.set_page_config(page_title="Sandbox", layout="wide")
st.title("Sandbox - interactive latency decomposition")
st.caption("Drag any slider; the analytical engine recomputes instantly. "
           "All four layers (topology, routing, transport, congestion) compose into the bar chart.")

# -------- Preset --------
preset_keys = list(PRESETS.keys())
preset_labels = [PRESETS[k].name for k in preset_keys]
default_preset_idx = 0

with st.sidebar:
    st.header("Scenario")
    preset_idx = st.selectbox(
        "Literature preset",
        range(len(preset_keys)),
        index=default_preset_idx,
        format_func=lambda i: preset_labels[i],
        help="Sliders below are seeded from the chosen preset.",
    )
    base = PRESETS[preset_keys[preset_idx]]

    st.divider()
    st.header("Topology")
    topology_kind = st.selectbox(
        "Topology", ["cloud", "edge_cdn", "clos", "wan_backbone"],
        index=["cloud", "edge_cdn", "clos", "wan_backbone"].index(base.topology.kind),
    )
    distance_km = st.slider("Distance (km)", 0.1, 12000.0,
                            float(base.topology.distance_km), step=10.0)
    hops = st.slider("Logical hops (WAN)", 2, 16, int(base.topology.hops))
    bw_gbps = st.slider("Link bandwidth (Gbps)", 0.1, 100.0,
                        float(base.topology.link_bandwidth_gbps), step=0.1)
    proc_us = st.slider("Per-hop processing (us)", 0.0, 500.0,
                        float(base.topology.per_hop_processing_us), step=1.0)
    asymmetry = st.slider("Topology asymmetry", 0.0, 1.0,
                          float(base.topology.asymmetry), step=0.05,
                          help="Higher asymmetry exposes ECMP collisions; CONGA/DRILL absorb them.")
    clos_k = st.slider("Clos k (only for Clos topo)", 2, 8, int(base.topology.clos_k))

    st.divider()
    st.header("Routing")
    routing_kind = st.selectbox(
        "Routing strategy", ["shortest_path", "ecmp", "conga", "drill"],
        index=["shortest_path", "ecmp", "conga", "drill"].index(base.routing.kind),
    )

    st.divider()
    st.header("Transport")
    transport_kind = st.selectbox(
        "Transport", ["tcp", "udp", "quic"],
        index=["tcp", "udp", "quic"].index(base.transport.kind),
    )
    use_tls = st.checkbox("TLS handshake (TCP only)", value=base.transport.use_tls)
    use_0rtt = st.checkbox("0-RTT resumption (QUIC)", value=base.transport.use_0rtt)
    streams = st.slider("Multiplexed streams (QUIC)", 1, 32, int(base.transport.streams))
    mtu = st.selectbox("MTU (bytes)", [1500, 9000],
                       index=[1500, 9000].index(base.transport.mtu_bytes))

    st.divider()
    st.header("Congestion control")
    cc_kind = st.selectbox(
        "CC algorithm", ["none", "reno", "cubic", "dctcp", "bbr", "homa"],
        index=["none", "reno", "cubic", "dctcp", "bbr", "homa"].index(base.congestion.cc),
    )
    aqm_kind = st.selectbox(
        "AQM", ["taildrop", "red", "codel"],
        index=["taildrop", "red", "codel"].index(base.congestion.aqm),
    )
    buffer_kb = st.slider("Per-port buffer (KB)", 1, 5000,
                          max(1, base.congestion.buffer_bytes // 1000))
    ecn = st.checkbox("ECN enabled", value=base.congestion.ecn_enabled)
    codel_target = st.slider("CoDel target (ms)", 1.0, 50.0,
                             float(base.congestion.codel_target_ms), step=0.5)

    st.divider()
    st.header("Traffic")
    utilization = st.slider("Offered load (utilization)", 0.0, 1.5,
                            float(base.traffic.utilization), step=0.01,
                            help=">1.0 = oversubscribed; analytical model saturates.")
    n_flows = st.slider("Concurrent flows", 1, 64, int(base.traffic.n_flows))
    loss_rate = st.slider("Injected loss rate", 0.0, 0.10,
                          float(base.traffic.loss_rate), step=0.001, format="%.3f")

# -------- Build spec from sliders --------
spec = ScenarioSpec(
    name=base.name,
    topology=TopologySpec(
        kind=topology_kind, distance_km=distance_km, hops=hops,
        link_bandwidth_gbps=bw_gbps, per_hop_processing_us=proc_us,
        clos_k=clos_k, asymmetry=asymmetry,
    ),
    routing=RoutingSpec(kind=routing_kind),
    transport=TransportSpec(
        kind=transport_kind, use_tls=use_tls, use_0rtt=use_0rtt,
        streams=streams, mtu_bytes=mtu,
    ),
    congestion=CongestionSpec(
        cc=cc_kind, aqm=aqm_kind, buffer_bytes=buffer_kb * 1000,
        ecn_enabled=ecn, codel_target_ms=codel_target,
    ),
    traffic=TrafficSpec(
        utilization=utilization, n_flows=n_flows, loss_rate=loss_rate,
    ),
)

# -------- Compute --------
brk = compute(spec)

# Headline metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("One-way latency", f"{brk.total_ms:.2f} ms")
col2.metric("RTT", f"{brk.total_ms * 2:.2f} ms")
col3.metric("Propagation floor", f"{brk.propagation_ms:.2f} ms",
            help="Cannot be reduced without shorter physical path.")
col4.metric("Queueing", f"{brk.queueing_ms:.2f} ms",
            help="Driven by CC algorithm + AQM + utilization.")

st.divider()

# Two-column layout: decomposition + comparison
left, right = st.columns([3, 2])

with left:
    st.subheader("Latency decomposition (one-way)")
    log_y = st.toggle("Log Y axis", value=False)
    fig = stacked_bar({"Current": brk}, log_y=log_y)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Topology")
    g = topo.build(spec.topology)
    src, dst = topo.endpoints(g)
    import networkx as nx
    path = nx.shortest_path(g, src, dst)
    st.plotly_chart(topology_figure(g, highlight_path=path), use_container_width=True)
    st.caption(f"Path: {' -> '.join(path)}")

st.divider()

# Quick comparison: current vs preset baseline
with st.expander("Compare against another preset"):
    other_idx = st.selectbox(
        "Compare with",
        range(len(preset_keys)),
        index=(default_preset_idx + 1) % len(preset_keys),
        format_func=lambda i: preset_labels[i],
        key="compare_preset",
    )
    other_spec = PRESETS[preset_keys[other_idx]]
    other_brk = compute(other_spec)
    fig2 = stacked_bar({spec.name: brk, other_spec.name: other_brk})
    st.plotly_chart(fig2, use_container_width=True)
    delta = brk.total_ms - other_brk.total_ms
    st.caption(f"Delta vs. {other_spec.name}: **{delta:+.2f} ms** "
               f"({brk.total_ms:.2f} vs {other_brk.total_ms:.2f}).")

# Component breakdown table
with st.expander("Numerical breakdown"):
    rows = brk.as_dict()
    rows["Total"] = brk.total_ms
    st.table({"Component": list(rows.keys()),
              "Latency (ms)": [f"{v:.3f}" for v in rows.values()]})
