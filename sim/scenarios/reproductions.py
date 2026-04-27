"""Pre-baked reproduction scenarios.

Each function returns a `ScenarioSpec` calibrated to a specific lit-review claim.
The `Reproductions` UI page calls them and renders the DES output.
"""

from sim.spec import (
    CongestionSpec,
    RoutingSpec,
    ScenarioSpec,
    TopologySpec,
    TrafficSpec,
    TransportSpec,
)


def bufferbloat_cubic() -> ScenarioSpec:
    """CUBIC + tail-drop on a deep-buffer WAN link. Bufferbloat headline."""
    return ScenarioSpec(
        name="CUBIC + Tail-Drop (bufferbloat)",
        topology=TopologySpec(kind="wan_backbone", distance_km=2000.0, hops=4,
                              link_bandwidth_gbps=0.1),
        transport=TransportSpec(kind="tcp", use_tls=False),
        congestion=CongestionSpec(cc="cubic", aqm="taildrop", buffer_bytes=1_000_000),
        traffic=TrafficSpec(utilization=0.9, n_flows=1, flow_size_bytes=10_000_000),
        paper_anchor="Gettys bufferbloat; CUBIC RFC 8312",
    )


def bufferbloat_dctcp() -> ScenarioSpec:
    s = bufferbloat_cubic()
    return ScenarioSpec(
        name="DCTCP + ECN (small standing queue)",
        topology=s.topology,
        transport=s.transport,
        congestion=CongestionSpec(cc="dctcp", aqm="taildrop", ecn_enabled=True,
                                  buffer_bytes=1_000_000),
        traffic=s.traffic,
        paper_anchor="DCTCP (Alizadeh et al. 2010)",
    )


def bufferbloat_bbr() -> ScenarioSpec:
    s = bufferbloat_cubic()
    return ScenarioSpec(
        name="BBR (BDP-tracking)",
        topology=s.topology,
        transport=s.transport,
        congestion=CongestionSpec(cc="bbr", aqm="taildrop", buffer_bytes=1_000_000),
        traffic=s.traffic,
        paper_anchor="BBR (Cardwell et al. 2017)",
    )


def codel_capped() -> ScenarioSpec:
    s = bufferbloat_cubic()
    return ScenarioSpec(
        name="CUBIC + CoDel (queue capped near target)",
        topology=s.topology,
        transport=s.transport,
        congestion=CongestionSpec(cc="cubic", aqm="codel", buffer_bytes=1_000_000,
                                  codel_target_ms=5.0),
        traffic=s.traffic,
        paper_anchor="CoDel (Nichols & Jacobson 2012)",
    )


def incast_cubic() -> ScenarioSpec:
    """N-to-1 incast on a Clos with a shallow per-port buffer.
    The CUBIC variant is expected to suffer RTO retransmits and tail FCT."""
    return ScenarioSpec(
        name="CUBIC incast (8 senders)",
        topology=TopologySpec(kind="clos", distance_km=0.5, clos_k=4,
                              link_bandwidth_gbps=10.0, per_hop_processing_us=1.0),
        transport=TransportSpec(kind="tcp", use_tls=False, mtu_bytes=9000),
        congestion=CongestionSpec(cc="cubic", aqm="taildrop", buffer_bytes=200_000),
        traffic=TrafficSpec(utilization=0.7, n_flows=8, flow_size_bytes=64_000),
        paper_anchor="DCTCP / Bing incast scenario",
    )


def incast_dctcp() -> ScenarioSpec:
    s = incast_cubic()
    return ScenarioSpec(
        name="DCTCP incast (8 senders)",
        topology=s.topology,
        transport=s.transport,
        congestion=CongestionSpec(cc="dctcp", aqm="taildrop", ecn_enabled=True,
                                  buffer_bytes=200_000),
        traffic=s.traffic,
        paper_anchor="DCTCP / Bing incast scenario",
    )
