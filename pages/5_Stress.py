"""Stress page: incast, load sweeps, loss injection."""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from sim.analytical import compute
from sim.scenarios import PRESETS
from sim.spec import (
    CongestionSpec, RoutingSpec, ScenarioSpec,
    TopologySpec, TrafficSpec, TransportSpec,
)

st.set_page_config(page_title="Stress", layout="wide")
st.title("Stress / load sweeps")
st.caption("Sweep utilization, fan-out, or loss; overlay multiple CC algorithms.")

with st.sidebar:
    sweep_var = st.selectbox("Sweep variable", ["utilization", "loss_rate", "n_flows"])
    cc_choices = st.multiselect(
        "Congestion control algorithms",
        ["cubic", "dctcp", "bbr", "homa"],
        default=["cubic", "dctcp", "bbr"],
    )
    aqm_kind = st.selectbox("AQM", ["taildrop", "codel"], index=0)
    topology_kind = st.selectbox(
        "Topology", ["wan_backbone", "clos", "edge_cdn", "cloud"], index=0,
    )
    distance_km = st.slider("Distance (km)", 0.1, 12000.0, 4000.0, step=10.0)
    bw_gbps = st.slider("Bandwidth (Gbps)", 0.1, 100.0, 10.0, step=0.1)
    buffer_kb = st.slider("Buffer (KB)", 1, 5000, 1000)

# Sweep ranges
ranges = {
    "utilization": np.linspace(0.05, 0.99, 40),
    "loss_rate":   np.linspace(0.0, 0.05, 40),
    "n_flows":     np.array([1, 2, 4, 8, 16, 32, 64]),
}

rows = []
for cc in cc_choices:
    for v in ranges[sweep_var]:
        traffic = TrafficSpec(
            utilization=float(v) if sweep_var == "utilization" else 0.7,
            loss_rate=float(v) if sweep_var == "loss_rate" else 0.0,
            n_flows=int(v) if sweep_var == "n_flows" else 1,
        )
        spec = ScenarioSpec(
            topology=TopologySpec(kind=topology_kind, distance_km=distance_km,
                                  link_bandwidth_gbps=bw_gbps),
            transport=TransportSpec(kind="tcp"),
            congestion=CongestionSpec(cc=cc, aqm=aqm_kind, buffer_bytes=buffer_kb * 1000),
            traffic=traffic,
        )
        brk = compute(spec)
        rows.append({
            "CC": cc, sweep_var: float(v),
            "Total (ms)": brk.total_ms,
            "Queueing (ms)": brk.queueing_ms,
            "Retransmit/HOL (ms)": brk.retransmit_ms,
        })

df = pd.DataFrame(rows)

st.subheader(f"Total one-way latency vs {sweep_var}")
fig = px.line(df, x=sweep_var, y="Total (ms)", color="CC", markers=True,
              log_y=st.toggle("Log Y", value=True))
st.plotly_chart(fig, use_container_width=True)

st.subheader("Queue contribution only")
fig2 = px.line(df, x=sweep_var, y="Queueing (ms)", color="CC", markers=True,
               log_y=False)
st.plotly_chart(fig2, use_container_width=True)

with st.expander("Raw sweep data"):
    st.dataframe(df, use_container_width=True)
