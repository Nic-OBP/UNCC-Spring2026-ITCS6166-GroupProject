"""Property tests for analytical engine invariants.

Cheap and few; we are not building a product. Catches engine bugs early.
"""

import math

import pytest
from hypothesis import given, settings, strategies as st

from sim import constants as C
from sim.analytical import compute, queueing as Q
from sim.scenarios import PRESETS
from sim.spec import (
    CongestionSpec, RoutingSpec, ScenarioSpec,
    TopologySpec, TrafficSpec, TransportSpec,
)


def test_propagation_floor_is_anchor_at_4000km():
    expected = C.fiber_propagation_delay_ms(4000.0)
    assert math.isclose(expected, 20.2, abs_tol=0.5), (
        f"Expected ~20ms transcontinental one-way; got {expected:.3f}")


def test_total_latency_includes_propagation():
    spec = ScenarioSpec(
        topology=TopologySpec(distance_km=4000.0),
        traffic=TrafficSpec(utilization=0.1),
    )
    brk = compute(spec)
    assert brk.total_ms >= brk.propagation_ms


def test_breakdown_sum_matches_total():
    brk = compute(PRESETS["wan_modern_fiber_quic_bbr"])
    parts = sum(brk.as_dict().values())
    assert math.isclose(brk.total_ms, parts, rel_tol=1e-9)


@pytest.mark.parametrize("preset_key", list(PRESETS.keys()))
def test_all_presets_compute(preset_key):
    brk = compute(PRESETS[preset_key])
    assert brk.total_ms > 0
    assert brk.propagation_ms >= 0
    assert brk.queueing_ms >= 0


def test_dctcp_has_smaller_queue_than_cubic_at_high_load():
    base_topo = TopologySpec(kind="clos", distance_km=0.5, clos_k=4,
                             link_bandwidth_gbps=10.0, per_hop_processing_us=2.0)
    base_traffic = TrafficSpec(utilization=0.85, n_flows=8)
    cubic = ScenarioSpec(
        topology=base_topo, traffic=base_traffic,
        congestion=CongestionSpec(cc="cubic", aqm="taildrop", buffer_bytes=1_000_000),
    )
    dctcp = ScenarioSpec(
        topology=base_topo, traffic=base_traffic,
        congestion=CongestionSpec(cc="dctcp", aqm="taildrop", ecn_enabled=True,
                                  buffer_bytes=200_000),
    )
    cb = compute(cubic)
    db = compute(dctcp)
    assert db.queueing_ms < cb.queueing_ms, (
        f"DCTCP queueing {db.queueing_ms:.2f} ms expected < CUBIC {cb.queueing_ms:.2f} ms")


def test_quic_0rtt_lower_handshake_than_tcp_tls():
    spec_tcp = ScenarioSpec(
        transport=TransportSpec(kind="tcp", use_tls=True, use_0rtt=False),
    )
    spec_quic = ScenarioSpec(
        transport=TransportSpec(kind="quic", use_tls=True, use_0rtt=True),
    )
    bt = compute(spec_tcp)
    bq = compute(spec_quic)
    assert bq.handshake_ms < bt.handshake_ms


def test_codel_caps_queue_near_target():
    spec = ScenarioSpec(
        topology=TopologySpec(kind="wan_backbone", distance_km=4000.0,
                              link_bandwidth_gbps=1.0),
        congestion=CongestionSpec(cc="cubic", aqm="codel", codel_target_ms=5.0,
                                  buffer_bytes=10_000_000),
        traffic=TrafficSpec(utilization=0.95),
    )
    brk = compute(spec)
    # CoDel should keep queue <= ~target * 1.2
    assert brk.queueing_ms <= 5.0 * 1.2 + 0.5


def test_routing_under_asymmetry_conga_better_than_ecmp():
    base_topo = TopologySpec(kind="clos", clos_k=4, asymmetry=0.5,
                             link_bandwidth_gbps=10.0)
    ecmp = ScenarioSpec(
        topology=base_topo,
        routing=RoutingSpec(kind="ecmp"),
        traffic=TrafficSpec(utilization=0.7, n_flows=8),
        congestion=CongestionSpec(cc="cubic", buffer_bytes=500_000),
    )
    conga = ScenarioSpec(
        topology=base_topo,
        routing=RoutingSpec(kind="conga"),
        traffic=TrafficSpec(utilization=0.7, n_flows=8),
        congestion=CongestionSpec(cc="cubic", buffer_bytes=500_000),
    )
    e = compute(ecmp)
    c = compute(conga)
    assert c.total_ms < e.total_ms


@given(util=st.floats(min_value=0.0, max_value=0.95),
       bw_gbps=st.floats(min_value=0.1, max_value=100.0))
@settings(max_examples=30, deadline=500)
def test_queue_delay_monotone_in_utilization(util, bw_gbps):
    bw_bps = bw_gbps * 1e9
    d_low = Q.queue_delay_at_utilization_ms(util * 0.5, bw_bps)
    d_high = Q.queue_delay_at_utilization_ms(util, bw_bps)
    assert d_high >= d_low - 1e-6


def test_loss_inflates_tcp_more_than_quic_with_streams():
    spec_tcp = ScenarioSpec(
        transport=TransportSpec(kind="tcp", streams=1),
        traffic=TrafficSpec(loss_rate=0.05),
    )
    spec_quic = ScenarioSpec(
        transport=TransportSpec(kind="quic", streams=8, use_0rtt=True),
        traffic=TrafficSpec(loss_rate=0.05),
    )
    bt = compute(spec_tcp)
    bq = compute(spec_quic)
    assert bq.retransmit_ms < bt.retransmit_ms
