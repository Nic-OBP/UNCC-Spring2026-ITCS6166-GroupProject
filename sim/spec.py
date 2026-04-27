"""ScenarioSpec — the contract between every simulator engine.

Frozen dataclasses so specs are hashable and cache keys are stable.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Literal, Optional

TopologyKind = Literal["cloud", "edge_cdn", "clos", "wan_backbone"]
RoutingKind = Literal["shortest_path", "ecmp", "conga", "drill"]
TransportKind = Literal["tcp", "udp", "quic"]
CCKind = Literal["none", "reno", "cubic", "dctcp", "bbr", "homa"]
AQMKind = Literal["taildrop", "red", "codel"]


@dataclass(frozen=True)
class TopologySpec:
    kind: TopologyKind = "wan_backbone"
    distance_km: float = 4000.0
    hops: int = 6
    link_bandwidth_gbps: float = 10.0
    per_hop_processing_us: float = 50.0
    clos_k: int = 4
    asymmetry: float = 0.0


@dataclass(frozen=True)
class RoutingSpec:
    kind: RoutingKind = "shortest_path"
    flowlet_timeout_us: float = 500.0
    drill_d_choices: int = 2


@dataclass(frozen=True)
class TransportSpec:
    kind: TransportKind = "tcp"
    use_tls: bool = True
    use_0rtt: bool = False
    streams: int = 1
    mtu_bytes: int = 1500


@dataclass(frozen=True)
class CongestionSpec:
    cc: CCKind = "cubic"
    aqm: AQMKind = "taildrop"
    buffer_bytes: int = 1_000_000
    ecn_enabled: bool = False
    codel_target_ms: float = 5.0


@dataclass(frozen=True)
class TrafficSpec:
    utilization: float = 0.7
    flow_size_bytes: int = 1_000_000
    n_flows: int = 1
    incast_fanout: int = 1
    loss_rate: float = 0.0


@dataclass(frozen=True)
class ScenarioSpec:
    name: str = "default"
    topology: TopologySpec = field(default_factory=TopologySpec)
    routing: RoutingSpec = field(default_factory=RoutingSpec)
    transport: TransportSpec = field(default_factory=TransportSpec)
    congestion: CongestionSpec = field(default_factory=CongestionSpec)
    traffic: TrafficSpec = field(default_factory=TrafficSpec)
    paper_anchor: Optional[str] = None

    def hash_key(self) -> str:
        s = json.dumps(asdict(self), sort_keys=True, default=str)
        return hashlib.sha1(s.encode()).hexdigest()[:16]
