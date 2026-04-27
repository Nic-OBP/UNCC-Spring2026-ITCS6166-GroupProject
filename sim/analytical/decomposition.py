"""End-to-end one-way latency decomposition.

The headline visualization of the simulator: every slider drives a recompute here.
Components: propagation + serialization + queueing + processing + retransmit + handshake.

CC-specific queueing behavior is modeled as a *behavioral surrogate* calibrated to
literature claims (DCTCP small standing queue, BBR ~2 BDP under contention,
CUBIC saturates buffer, CoDel caps near target). The DES engine in `sim/des/`
is the source of truth for tail behavior — this module returns mean values fast.
"""

from dataclasses import dataclass, replace

import networkx as nx

from sim import constants as C
from sim.analytical import queueing as Q
from sim.analytical import tcp_models as TCP
from sim.spec import ScenarioSpec
from sim.topology import builders as topo


@dataclass
class LatencyBreakdown:
    propagation_ms: float
    serialization_ms: float
    queueing_ms: float
    processing_ms: float
    retransmit_ms: float
    handshake_ms: float

    @property
    def total_ms(self) -> float:
        return (self.propagation_ms + self.serialization_ms + self.queueing_ms
                + self.processing_ms + self.retransmit_ms + self.handshake_ms)

    def as_dict(self) -> dict[str, float]:
        return {
            "Propagation": self.propagation_ms,
            "Serialization": self.serialization_ms,
            "Queueing": self.queueing_ms,
            "Processing": self.processing_ms,
            "Retransmit/HOL": self.retransmit_ms,
            "Handshake": self.handshake_ms,
        }


def _path_metrics(g: nx.DiGraph, src: str, dst: str) -> tuple[float, float, int, float]:
    """(prop_ms_total, min_bw_bps, hop_count, proc_us_total) along shortest path."""
    path = nx.shortest_path(g, src, dst)
    prop_ms = 0.0
    min_bw_bps = float("inf")
    proc_us = 0.0
    for a, b in zip(path, path[1:]):
        e = g[a][b]
        prop_ms += e["prop_ms"]
        min_bw_bps = min(min_bw_bps, e["bw_gbps"] * 1e9)
        proc_us += e["proc_us"]
    return prop_ms, min_bw_bps, len(path) - 1, proc_us


def _routing_load_balance_factor(spec: ScenarioSpec) -> float:
    """Effective utilization multiplier from routing under topology asymmetry.

    1.0 = ideal balance; >1 means some link becomes a hotspot.
    Coefficients are anchored to lit-review claims:
      - ECMP collisions on asymmetric paths (CONGA paper baseline)
      - CONGA ~5x better than ECMP under asymmetry
      - DRILL per-packet rebalancing — best
    """
    asym = spec.topology.asymmetry
    if spec.routing.kind == "ecmp":
        return 1.0 + asym * 0.6
    if spec.routing.kind == "shortest_path":
        return 1.0 + asym * 0.8
    if spec.routing.kind == "conga":
        return 1.0 + asym * 0.2
    if spec.routing.kind == "drill":
        return 1.0 + asym * 0.1
    return 1.0


def _cc_queue_delay_ms(spec: ScenarioSpec, link_bw_bps: float, base_rtt_s: float) -> float:
    """Per-hop bottleneck queueing delay implied by the CC + AQM choice.

    Behavioral surrogate calibrated to literature:
      cubic + taildrop: bufferbloat at high util
      cubic + codel:    sojourn capped near codel target
      dctcp:            small standing queue (~K * BDP)
      bbr (solo):       near-zero standing queue
      bbr (multi-flow): up to ~2 BDP standing queue
      homa:             near-zero (priority preempts long flows)
    """
    util = spec.traffic.utilization
    bdp_bytes = (link_bw_bps / 8.0) * base_rtt_s

    if spec.congestion.aqm == "codel":
        return spec.congestion.codel_target_ms * min(1.0, util * 1.2)

    cc = spec.congestion.cc
    if cc == "dctcp":
        standing_ms = (C.DCTCP_K_FRACTION * bdp_bytes * 8 / link_bw_bps) * 1000.0
        return standing_ms * util

    if cc == "bbr":
        n = spec.traffic.n_flows
        if n <= 1:
            return Q.queue_delay_at_utilization_ms(util, link_bw_bps,
                                                   spec.transport.mtu_bytes)
        bw_ms = bdp_bytes * 8 / link_bw_bps * 1000.0
        contention = min(2.0, 1.0 + 0.4 * (n - 1))
        return min(2.0 * bw_ms,
                   Q.queue_delay_at_utilization_ms(min(0.97, util * contention),
                                                   link_bw_bps, spec.transport.mtu_bytes))

    if cc == "homa":
        return 0.5 * Q.queue_delay_at_utilization_ms(util * 0.3, link_bw_bps,
                                                    spec.transport.mtu_bytes)

    if cc in ("cubic", "reno"):
        if util > 0.8:
            bloat = Q.buffer_bloat_delay_ms(spec.congestion.buffer_bytes, link_bw_bps)
            ramp = (util - 0.8) / 0.2
            base = Q.queue_delay_at_utilization_ms(0.8, link_bw_bps, spec.transport.mtu_bytes)
            return base + bloat * min(1.0, ramp)
        return Q.queue_delay_at_utilization_ms(util, link_bw_bps, spec.transport.mtu_bytes)

    return Q.queue_delay_at_utilization_ms(util, link_bw_bps, spec.transport.mtu_bytes)


def compute(spec: ScenarioSpec) -> LatencyBreakdown:
    """Compute end-to-end one-way latency decomposition for a scenario spec."""
    g = topo.build(spec.topology)
    src, dst = topo.endpoints(g)
    prop_ms, min_bw_bps, hops, proc_us = _path_metrics(g, src, dst)

    serial_ms = ((spec.transport.mtu_bytes * 8) / min_bw_bps) * 1000.0 * hops
    processing_ms = proc_us / 1000.0

    eff_util = min(0.999, spec.traffic.utilization * _routing_load_balance_factor(spec))
    eff_spec = spec
    if eff_util != spec.traffic.utilization:
        eff_spec = replace(spec, traffic=replace(spec.traffic, utilization=eff_util))

    base_rtt_s = max(0.001, 2.0 * (prop_ms + serial_ms + processing_ms) / 1000.0)
    queue_ms = _cc_queue_delay_ms(eff_spec, min_bw_bps, base_rtt_s)

    one_way = prop_ms + serial_ms + queue_ms + processing_ms
    rtt_ms = 2.0 * one_way

    handshake_rtts = TCP.handshake_overhead_rtts(
        spec.transport.kind, spec.transport.use_tls, spec.transport.use_0rtt
    )
    handshake_ms = handshake_rtts * rtt_ms

    rto_ms = C.DEFAULT_RTO_MS
    if spec.topology.kind == "clos":
        rto_ms = max(C.DC_RTO_US / 1000.0, rtt_ms * 2)
    retransmit_ms = TCP.hol_blocking_penalty_ms(
        spec.transport.kind, spec.traffic.loss_rate, rto_ms, spec.transport.streams
    )

    return LatencyBreakdown(
        propagation_ms=prop_ms,
        serialization_ms=serial_ms,
        queueing_ms=queue_ms,
        processing_ms=processing_ms,
        retransmit_ms=retransmit_ms,
        handshake_ms=handshake_ms,
    )
