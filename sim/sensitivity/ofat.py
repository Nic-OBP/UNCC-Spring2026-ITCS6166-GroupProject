"""One-factor-at-a-time sensitivity analysis (tornado chart input)."""

from dataclasses import replace
from typing import Callable

from sim.analytical import compute
from sim.spec import ScenarioSpec


# Each factor: (low, high, setter(spec, value) -> new_spec)
DEFAULT_NUMERIC_FACTORS: dict[str, tuple[float, float, Callable[[ScenarioSpec, float], ScenarioSpec]]] = {
    "Distance (km)": (
        50.0, 8000.0,
        lambda s, v: replace(s, topology=replace(s.topology, distance_km=float(v))),
    ),
    "Bandwidth (Gbps)": (
        0.1, 100.0,
        lambda s, v: replace(s, topology=replace(s.topology, link_bandwidth_gbps=float(v))),
    ),
    "Buffer (bytes)": (
        10_000, 5_000_000,
        lambda s, v: replace(s, congestion=replace(s.congestion, buffer_bytes=int(v))),
    ),
    "Utilization": (
        0.1, 0.95,
        lambda s, v: replace(s, traffic=replace(s.traffic, utilization=float(v))),
    ),
    "Loss rate": (
        0.0, 0.05,
        lambda s, v: replace(s, traffic=replace(s.traffic, loss_rate=float(v))),
    ),
    "Concurrent flows": (
        1, 32,
        lambda s, v: replace(s, traffic=replace(s.traffic, n_flows=int(v))),
    ),
    "Topology asymmetry": (
        0.0, 1.0,
        lambda s, v: replace(s, topology=replace(s.topology, asymmetry=float(v))),
    ),
    "Hops": (
        2, 16,
        lambda s, v: replace(s, topology=replace(s.topology, hops=int(v))),
    ),
    "Per-hop processing (us)": (
        0.0, 200.0,
        lambda s, v: replace(s, topology=replace(s.topology, per_hop_processing_us=float(v))),
    ),
}


def tornado(baseline: ScenarioSpec,
            factors: dict[str, tuple[float, float, Callable]] = None) -> list[dict]:
    """Sweep each factor across its low/high range; return sorted by range."""
    factors = factors if factors is not None else DEFAULT_NUMERIC_FACTORS
    base_lat = compute(baseline).total_ms
    rows: list[dict] = []
    for name, (lo, hi, setter) in factors.items():
        lo_lat = compute(setter(baseline, lo)).total_ms
        hi_lat = compute(setter(baseline, hi)).total_ms
        rows.append({
            "factor": name,
            "low_value": lo,
            "high_value": hi,
            "low_lat_ms": lo_lat,
            "high_lat_ms": hi_lat,
            "min_lat_ms": min(lo_lat, hi_lat),
            "max_lat_ms": max(lo_lat, hi_lat),
            "range_ms": abs(hi_lat - lo_lat),
            "baseline_ms": base_lat,
        })
    rows.sort(key=lambda r: r["range_ms"], reverse=True)
    return rows


def categorical_comparison(baseline: ScenarioSpec, dim: str) -> dict[str, float]:
    """Vary a categorical factor across all valid choices; return {choice: latency_ms}."""
    out: dict[str, float] = {}
    if dim == "cc":
        for c in ["cubic", "dctcp", "bbr", "homa"]:
            spec = replace(baseline, congestion=replace(baseline.congestion, cc=c))
            out[c] = compute(spec).total_ms
    elif dim == "aqm":
        for a in ["taildrop", "codel"]:
            spec = replace(baseline, congestion=replace(baseline.congestion, aqm=a))
            out[a] = compute(spec).total_ms
    elif dim == "transport":
        for t in ["tcp", "udp", "quic"]:
            spec = replace(baseline, transport=replace(baseline.transport, kind=t))
            out[t] = compute(spec).total_ms
    elif dim == "routing":
        for r in ["shortest_path", "ecmp", "conga", "drill"]:
            spec = replace(baseline, routing=replace(baseline.routing, kind=r))
            out[r] = compute(spec).total_ms
    elif dim == "topology":
        for tk in ["wan_backbone", "cloud", "edge_cdn", "clos"]:
            spec = replace(baseline, topology=replace(baseline.topology, kind=tk))
            out[tk] = compute(spec).total_ms
    else:
        raise ValueError(f"unknown dim {dim}")
    return out
