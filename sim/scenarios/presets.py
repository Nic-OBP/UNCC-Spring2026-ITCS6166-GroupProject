"""Literature-calibrated scenario presets.

Each preset names the lit-review claim or anchor it is intended to reproduce.
Users can load a preset in the Sandbox and then override any slider.
"""

from sim.spec import (
    CongestionSpec,
    RoutingSpec,
    ScenarioSpec,
    TopologySpec,
    TrafficSpec,
    TransportSpec,
)

PRESETS: dict[str, ScenarioSpec] = {
    "wan_legacy_cable_cubic": ScenarioSpec(
        name="WAN Legacy (Cable + TCP/CUBIC + Tail-Drop)",
        topology=TopologySpec(kind="wan_backbone", distance_km=4000.0, hops=8,
                              link_bandwidth_gbps=1.0, per_hop_processing_us=100.0),
        routing=RoutingSpec(kind="shortest_path"),
        transport=TransportSpec(kind="tcp", use_tls=True, use_0rtt=False, streams=1),
        congestion=CongestionSpec(cc="cubic", aqm="taildrop", buffer_bytes=2_000_000),
        traffic=TrafficSpec(utilization=0.85, n_flows=4, loss_rate=0.001),
        paper_anchor="lit_review_section_4 (CUBIC bufferbloat)",
    ),

    "wan_modern_fiber_quic_bbr": ScenarioSpec(
        name="WAN Modern (Fiber + QUIC 0-RTT + BBR + CoDel)",
        topology=TopologySpec(kind="wan_backbone", distance_km=4000.0, hops=8,
                              link_bandwidth_gbps=10.0, per_hop_processing_us=50.0),
        routing=RoutingSpec(kind="shortest_path"),
        transport=TransportSpec(kind="quic", use_tls=True, use_0rtt=True, streams=4),
        congestion=CongestionSpec(cc="bbr", aqm="codel", buffer_bytes=200_000,
                                  codel_target_ms=5.0),
        traffic=TrafficSpec(utilization=0.85, n_flows=4, loss_rate=0.001),
        paper_anchor="QUIC paper + BBR + CoDel sections",
    ),

    "edge_cdn_quic": ScenarioSpec(
        name="Edge CDN (Fiber + QUIC + DCTCP)",
        topology=TopologySpec(kind="edge_cdn", distance_km=4000.0, hops=3,
                              link_bandwidth_gbps=10.0),
        routing=RoutingSpec(kind="shortest_path"),
        transport=TransportSpec(kind="quic", use_tls=True, use_0rtt=True, streams=4),
        congestion=CongestionSpec(cc="dctcp", aqm="taildrop", ecn_enabled=True,
                                  buffer_bytes=200_000),
        traffic=TrafficSpec(utilization=0.7, n_flows=2),
        paper_anchor="lit_review (edge computing reduces distance)",
    ),

    "datacenter_clos_dctcp": ScenarioSpec(
        name="Datacenter Clos (DCTCP + ECMP)",
        topology=TopologySpec(kind="clos", distance_km=0.5, clos_k=4,
                              link_bandwidth_gbps=10.0, per_hop_processing_us=2.0),
        routing=RoutingSpec(kind="ecmp"),
        transport=TransportSpec(kind="tcp", use_tls=False, mtu_bytes=9000),
        congestion=CongestionSpec(cc="dctcp", aqm="taildrop", ecn_enabled=True,
                                  buffer_bytes=200_000),
        traffic=TrafficSpec(utilization=0.7, n_flows=8),
        paper_anchor="DCTCP (Microsoft Bing 1.15% -> 0% timeouts)",
    ),

    "datacenter_clos_homa": ScenarioSpec(
        name="Datacenter Clos (Homa P99 < 15us)",
        topology=TopologySpec(kind="clos", distance_km=0.2, clos_k=4,
                              link_bandwidth_gbps=10.0, per_hop_processing_us=1.0),
        routing=RoutingSpec(kind="ecmp"),
        transport=TransportSpec(kind="udp", mtu_bytes=9000),
        congestion=CongestionSpec(cc="homa", aqm="taildrop", buffer_bytes=20_000),
        traffic=TrafficSpec(utilization=0.8, n_flows=16, flow_size_bytes=10_000),
        paper_anchor="Homa (P99 < 15us at 80% load on 10Gbps)",
    ),
}


def get_preset(key: str) -> ScenarioSpec:
    return PRESETS[key]
