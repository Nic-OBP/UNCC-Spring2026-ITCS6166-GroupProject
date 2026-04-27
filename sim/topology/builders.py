"""Topology builders. Each returns a NetworkX DiGraph annotated with link metadata
(distance_km, bw_gbps, prop_ms, proc_us). Edges are added in both directions.
"""

from __future__ import annotations

import networkx as nx

from sim import constants as C
from sim.spec import TopologySpec


def build(spec: TopologySpec) -> nx.DiGraph:
    builders = {
        "cloud": _cloud,
        "edge_cdn": _edge_cdn,
        "clos": _clos,
        "wan_backbone": _wan_backbone,
    }
    return builders[spec.kind](spec)


def endpoints(g: nx.DiGraph) -> tuple[str, str]:
    kind = g.graph.get("kind")
    if kind in ("cloud", "wan_backbone"):
        return "client", "server"
    if kind == "edge_cdn":
        return "client", "edge_pop"
    if kind == "clos":
        hosts = sorted(n for n in g.nodes if n.startswith("host"))
        return hosts[0], hosts[-1]
    nodes = list(g.nodes)
    return nodes[0], nodes[-1]


def _link(g: nx.DiGraph, a: str, b: str, distance_km: float,
          bw_gbps: float, proc_us: float) -> None:
    prop_ms = C.fiber_propagation_delay_ms(distance_km)
    attrs = {
        "distance_km": distance_km,
        "bw_gbps": bw_gbps,
        "prop_ms": prop_ms,
        "proc_us": proc_us,
    }
    g.add_edge(a, b, **attrs)
    g.add_edge(b, a, **attrs)


def _cloud(spec: TopologySpec) -> nx.DiGraph:
    g = nx.DiGraph(name="cloud", kind="cloud")
    middle = max(100.0, spec.distance_km - 30.0)
    seg = middle / 4
    _link(g, "client", "isp_edge", 5.0, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    _link(g, "isp_edge", "backbone1", seg, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    _link(g, "backbone1", "backbone2", seg * 2, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    _link(g, "backbone2", "region", seg, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    _link(g, "region", "server", 25.0, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    return g


def _edge_cdn(spec: TopologySpec) -> nx.DiGraph:
    g = nx.DiGraph(name="edge_cdn", kind="edge_cdn")
    edge_dist = min(max(spec.distance_km * 0.05, 5.0), 100.0)
    _link(g, "client", "isp_edge", 5.0, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    _link(g, "isp_edge", "edge_pop", edge_dist, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    _link(g, "edge_pop", "origin", spec.distance_km, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    return g


def _clos(spec: TopologySpec) -> nx.DiGraph:
    g = nx.DiGraph(name="clos", kind="clos")
    k = max(2, spec.clos_k)
    leaves = [f"leaf{i}" for i in range(k)]
    spines = [f"spine{i}" for i in range(k)]
    for i, leaf in enumerate(leaves):
        host = f"host{i}"
        _link(g, host, leaf, 0.05, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    for li, leaf in enumerate(leaves):
        for si, spine in enumerate(spines):
            sign = 1.0 if (li + si) % 2 == 0 else -1.0
            asym = 1.0 + spec.asymmetry * 0.5 * sign
            _link(g, leaf, spine, max(0.05, 0.5 * asym),
                  spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    return g


def _wan_backbone(spec: TopologySpec) -> nx.DiGraph:
    g = nx.DiGraph(name="wan_backbone", kind="wan_backbone")
    n = max(3, spec.hops)
    nodes = ["client"] + [f"pop{i}" for i in range(n - 2)] + ["server"]
    seg = spec.distance_km / max(1, n - 1)
    for a, b in zip(nodes, nodes[1:]):
        _link(g, a, b, seg, spec.link_bandwidth_gbps, spec.per_hop_processing_us)
    return g
