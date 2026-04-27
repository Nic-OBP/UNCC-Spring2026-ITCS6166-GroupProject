"""Reproductions page: replays of literature findings.

Tabs that have a packet-level DES backend:
  - Bufferbloat (CUBIC/DCTCP/BBR)
  - DCTCP incast
  - CoDel vs Tail-Drop

Tabs that use the analytical engine for parameter sweeps (DES Phase 3 will swap in):
  - QUIC HOL under loss
  - CONGA asymmetry
  - Homa P99
"""

import statistics
from dataclasses import replace

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from sim.analytical import compute
from sim.des import run_des
from sim.scenarios import PRESETS
from sim.scenarios.reproductions import (
    bufferbloat_bbr,
    bufferbloat_cubic,
    bufferbloat_dctcp,
    codel_capped,
    incast_cubic,
    incast_dctcp,
)
from sim.spec import (
    CongestionSpec, RoutingSpec, ScenarioSpec,
    TopologySpec, TrafficSpec, TransportSpec,
)
from ui.components.fct_cdf import fct_cdf, fct_summary_table
from ui.components.queue_timeseries import queue_evolution

st.set_page_config(page_title="Reproductions", layout="wide")
st.title("Literature reproductions")
st.caption("DES runs of scenarios calibrated to lit-review claims, plus analytical "
           "parameter sweeps for tabs not yet wired to DES.")


@st.cache_data(show_spinner="Running discrete-event simulation...", persist="disk")
def _cached_run(spec_hash: str, _spec, max_sim_time: float = 5.0,
                max_packets: int = 200_000):
    return run_des(_spec, max_sim_time=max_sim_time, max_packets=max_packets)


def _run(spec, max_sim_time=5.0):
    return _cached_run(spec.hash_key(), spec, max_sim_time=max_sim_time)


def _summary_row(name: str, res):
    qd = [q for _, q in res.queue_history]
    fct = [f.fct_ms for f in res.flows.values() if f.fct_ms is not None]
    rtts_ms = [r * 1000 for f in res.flows.values() for r in f.rtt_samples]
    return {
        "Scenario": name,
        "Avg FCT (ms)": f"{statistics.mean(fct):.1f}" if fct else "--",
        "P99 FCT (ms)": f"{sorted(fct)[int(0.99*(len(fct)-1))]:.1f}" if fct else "--",
        "Max queue (KB)": f"{max(qd) / 1000:.1f}" if qd else "--",
        "Avg queue (KB)": f"{statistics.mean(qd) / 1000:.2f}" if qd else "--",
        "Avg RTT (ms)": f"{statistics.mean(rtts_ms):.2f}" if rtts_ms else "--",
        "Drops": res.total_drops,
    }


tabs = st.tabs([
    "Bufferbloat (CUBIC/DCTCP/BBR)",
    "DCTCP incast",
    "CoDel vs Tail-Drop",
    "QUIC HOL under loss",
    "CONGA asymmetry",
    "Homa P99",
])

# -------- Tab 1: bufferbloat --------
with tabs[0]:
    st.subheader("Bufferbloat: CUBIC fills the buffer; DCTCP and BBR keep it shallow")
    st.caption("Single 10 MB flow over a 2000 km, 100 Mbps link with a 1 MB tail-drop buffer "
               "(deliberately oversized). Watch the bottleneck queue evolve.")
    cubic = _run(bufferbloat_cubic())
    dctcp = _run(bufferbloat_dctcp())
    bbr   = _run(bufferbloat_bbr())
    st.plotly_chart(queue_evolution({
        "CUBIC + Tail-Drop": cubic.queue_history,
        "DCTCP + ECN":       dctcp.queue_history,
        "BBR":               bbr.queue_history,
    }), use_container_width=True)
    st.markdown("**Lit-review anchor:** *DCTCP achieves ~90% buffer reduction vs TCP; "
                "BBR keeps RTT near minRTT, with YouTube median RTT down 53%.*")
    st.dataframe([_summary_row("CUBIC + Tail-Drop", cubic),
                  _summary_row("DCTCP + ECN", dctcp),
                  _summary_row("BBR", bbr)],
                 use_container_width=True, hide_index=True)


# -------- Tab 2: DCTCP incast --------
with tabs[1]:
    st.subheader("DCTCP incast: many senders, one receiver, shallow buffer")
    st.caption("Eight senders fire 64 KB RPCs through a Clos topology with a 200 KB "
               "switch buffer. CUBIC suffers RTO-driven tail latency; DCTCP's ECN "
               "feedback prevents the buildup.")
    cubic_in = _run(incast_cubic(), max_sim_time=2.0)
    dctcp_in = _run(incast_dctcp(), max_sim_time=2.0)
    fcts = {
        "CUBIC + Tail-Drop": [f.fct_ms for f in cubic_in.flows.values() if f.fct_ms is not None],
        "DCTCP + ECN":       [f.fct_ms for f in dctcp_in.flows.values() if f.fct_ms is not None],
    }
    st.plotly_chart(fct_cdf(fcts, log_x=True), use_container_width=True)
    st.plotly_chart(queue_evolution({
        "CUBIC + Tail-Drop": cubic_in.queue_history,
        "DCTCP + ECN":       dctcp_in.queue_history,
    }), use_container_width=True)
    st.markdown("**Lit-review anchor:** *Microsoft Bing query timeouts dropped from 1.15% "
                "to 0% with DCTCP; median short-flow FCT < 1 ms vs TCP's 19 ms.*")
    st.table(fct_summary_table(fcts))


# -------- Tab 3: CoDel vs Tail-Drop --------
with tabs[2]:
    st.subheader("CoDel: AQM caps the standing queue near 5 ms target")
    st.caption("Same CUBIC sender, same deep buffer, same workload. The only difference "
               "is the queue discipline.")
    cubic_td = _run(bufferbloat_cubic())
    cubic_cd = _run(codel_capped())
    st.plotly_chart(queue_evolution({
        "CUBIC + Tail-Drop": cubic_td.queue_history,
        "CUBIC + CoDel":     cubic_cd.queue_history,
    }), use_container_width=True)
    st.markdown("**Lit-review anchor:** *CoDel sojourn 2.7 ms median vs hundreds of ms with "
                "tail-drop; FQ-CoDel is now the Linux default.*")
    st.dataframe([_summary_row("CUBIC + Tail-Drop", cubic_td),
                  _summary_row("CUBIC + CoDel", cubic_cd)],
                 use_container_width=True, hide_index=True)


# -------- Tab 4: QUIC HOL under loss --------
with tabs[3]:
    st.subheader("QUIC head-of-line: stream multiplexing isolates loss")
    st.caption("Sweep loss rate; compare TCP (single ordered stream) against QUIC with "
               "1, 4, 16 streams. QUIC's per-stream HOL means a lost packet only stalls "
               "*its* stream, so per-stream penalty divides by the stream count.")

    base = ScenarioSpec(
        topology=TopologySpec(kind="wan_backbone", distance_km=4000.0,
                              link_bandwidth_gbps=10.0, hops=8),
        congestion=CongestionSpec(cc="cubic", aqm="taildrop", buffer_bytes=500_000),
        traffic=TrafficSpec(utilization=0.5, n_flows=1, loss_rate=0.0),
    )
    losses = np.linspace(0.0, 0.05, 25)
    rows = []
    for ls in losses:
        for label, transport in [
            ("TCP (1 stream)",       TransportSpec(kind="tcp", use_tls=True, streams=1)),
            ("QUIC, 1 stream, 0-RTT", TransportSpec(kind="quic", use_tls=True, use_0rtt=True, streams=1)),
            ("QUIC, 4 streams, 0-RTT", TransportSpec(kind="quic", use_tls=True, use_0rtt=True, streams=4)),
            ("QUIC, 16 streams, 0-RTT", TransportSpec(kind="quic", use_tls=True, use_0rtt=True, streams=16)),
        ]:
            spec = replace(base, transport=transport,
                           traffic=replace(base.traffic, loss_rate=float(ls)))
            brk = compute(spec)
            rows.append({"loss_rate": float(ls), "transport": label,
                         "Total (ms)": brk.total_ms,
                         "Retransmit (ms)": brk.retransmit_ms,
                         "Handshake (ms)": brk.handshake_ms})
    df = pd.DataFrame(rows)
    fig = px.line(df, x="loss_rate", y="Total (ms)", color="transport",
                  markers=True, log_y=True)
    fig.update_layout(xaxis_title="Loss rate", height=400)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Lit-review anchor:** *QUIC 0-RTT achieved on 88% of desktop / 68% of "
                "mobile connections; Google Search latency down 8% mean / 16.7% P99 "
                "(desktop); 140% lower mean connection time on high-RTT, lossy networks.*")
    fig2 = px.line(df, x="loss_rate", y="Retransmit (ms)", color="transport",
                   markers=True)
    fig2.update_layout(xaxis_title="Loss rate", height=300)
    st.plotly_chart(fig2, use_container_width=True)


# -------- Tab 5: CONGA asymmetry --------
with tabs[4]:
    st.subheader("CONGA / DRILL: routing absorbs topology asymmetry")
    st.caption("Sweep topology asymmetry; compare ECMP, CONGA, and DRILL on a Clos "
               "fabric under sustained load. The lit-review anchor: CONGA 5x better "
               "FCT than ECMP under asymmetry; DRILL 2.1x tail reduction.")

    base = ScenarioSpec(
        topology=TopologySpec(kind="clos", clos_k=4, link_bandwidth_gbps=10.0,
                              per_hop_processing_us=2.0),
        transport=TransportSpec(kind="tcp", use_tls=False, mtu_bytes=9000),
        congestion=CongestionSpec(cc="dctcp", aqm="taildrop", ecn_enabled=True,
                                  buffer_bytes=500_000),
        traffic=TrafficSpec(utilization=0.7, n_flows=8),
    )
    asyms = np.linspace(0.0, 1.0, 21)
    rows = []
    for a in asyms:
        for r in ["ecmp", "shortest_path", "conga", "drill"]:
            spec = replace(base,
                           topology=replace(base.topology, asymmetry=float(a)),
                           routing=replace(base.routing, kind=r))
            brk = compute(spec)
            rows.append({"asymmetry": float(a), "routing": r,
                         "Total (ms)": brk.total_ms,
                         "Queueing (ms)": brk.queueing_ms})
    df = pd.DataFrame(rows)
    fig = px.line(df, x="asymmetry", y="Total (ms)", color="routing", markers=True)
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    fig2 = px.line(df, x="asymmetry", y="Queueing (ms)", color="routing", markers=True)
    fig2.update_layout(height=300)
    st.plotly_chart(fig2, use_container_width=True)
    st.markdown("**Lit-review anchor:** *CONGA 5x better flow completion times vs ECMP "
                "under asymmetry; DRILL 1.3-1.4x lower mean FCT than CONGA, 2.1x "
                "P99.99 reduction at 80% load.*")


# -------- Tab 6: Homa P99 --------
with tabs[5]:
    st.subheader("Homa: receiver-driven priorities for sub-15us P99")
    st.caption("Sweep utilization; compare Homa, DCTCP, and CUBIC on a 10 Gbps Clos. "
               "Homa's surrogate: receiver-driven priority preempts long flows, "
               "keeping short-flow latency near propagation floor.")

    base = ScenarioSpec(
        topology=TopologySpec(kind="clos", clos_k=4, link_bandwidth_gbps=10.0,
                              per_hop_processing_us=1.0),
        transport=TransportSpec(kind="udp", mtu_bytes=9000),
        congestion=CongestionSpec(cc="homa", buffer_bytes=20_000),
        traffic=TrafficSpec(utilization=0.5, n_flows=16, flow_size_bytes=10_000),
    )
    utils = np.linspace(0.1, 0.95, 18)
    rows = []
    for u in utils:
        for cc in ["homa", "dctcp", "cubic"]:
            spec = replace(base,
                           congestion=replace(base.congestion, cc=cc,
                                              ecn_enabled=(cc == "dctcp")),
                           traffic=replace(base.traffic, utilization=float(u)))
            brk = compute(spec)
            rows.append({"utilization": float(u), "cc": cc,
                         "Total (ms)": brk.total_ms,
                         "Queueing (ms)": brk.queueing_ms})
    df = pd.DataFrame(rows)
    fig = px.line(df, x="utilization", y="Total (ms)", color="cc", markers=True,
                  log_y=True)
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Lit-review anchor:** *Homa P99 < 15us at 80% load on 10 Gbps; "
                "Linux-kernel implementation 7-83x lower P99 than TCP/DCTCP across "
                "four workloads.*")
