"""DES runner: dispatches a ScenarioSpec to a topology-appropriate simulation.

Phase 2 supports a single dumbbell (N senders -> bottleneck -> 1 receiver),
which is sufficient for the marquee scenarios:
  - DCTCP / CUBIC incast (N senders, one bottleneck)
  - BBR / CUBIC bufferbloat (1 sender, deep buffer)
  - QUIC HOL (1 sender, injected loss)
  - CoDel vs Tail-Drop (1 sender, deep buffer)

Phase 3 will generalize to multi-hop NetworkX paths and routing strategies.
"""

import networkx as nx
import simpy

from sim.aqm import CoDel, TailDrop
from sim.aqm.base import AQM
from sim.congestion import CC_REGISTRY, CubicCC
from sim.congestion.base import CongestionControl
from sim.des.engine import SimResult
from sim.des.hosts import Receiver, TCPSender
from sim.des.links import Link
from sim.spec import ScenarioSpec
from sim.topology import builders as topo


def _build_aqm(spec: ScenarioSpec) -> AQM:
    if spec.congestion.aqm == "codel":
        return CoDel(target_ms=spec.congestion.codel_target_ms)
    ecn = spec.congestion.ecn_enabled or spec.congestion.cc == "dctcp"
    return TailDrop(ecn_enabled=ecn)


def _make_cc(spec: ScenarioSpec) -> CongestionControl:
    cls = CC_REGISTRY.get(spec.congestion.cc, CubicCC)
    # Datacenter incast scenarios benefit from a small initial cwnd so the burst
    # doesn't blow past the switch buffer before any feedback reaches the sender.
    if spec.topology.kind == "clos" and spec.traffic.n_flows >= 4:
        return cls(mss=spec.transport.mtu_bytes, initial_cwnd_packets=2)
    return cls(mss=spec.transport.mtu_bytes)


def run_des(spec: ScenarioSpec, *, max_sim_time: float = 10.0,
            max_packets: int = 200_000) -> SimResult:
    env = simpy.Environment()

    g = topo.build(spec.topology)
    src, dst = topo.endpoints(g)
    path = nx.shortest_path(g, src, dst)
    prop_s = sum(g[a][b]["prop_ms"] for a, b in zip(path, path[1:])) / 1000.0

    bw_bps = spec.topology.link_bandwidth_gbps * 1e9
    aqm = _build_aqm(spec)
    bottleneck = Link(env, name="bottleneck", bw_bps=bw_bps, prop_s=prop_s,
                      buffer_bytes=spec.congestion.buffer_bytes, aqm=aqm)

    n_flows = max(spec.traffic.n_flows, spec.traffic.incast_fanout, 1)
    flow_size = spec.traffic.flow_size_bytes
    rto_s = 0.2 if spec.topology.kind != "clos" else 0.005

    senders: dict[int, TCPSender] = {}
    for i in range(n_flows):
        cc = _make_cc(spec)
        senders[i] = TCPSender(
            env, flow_id=i, total_bytes=flow_size,
            mss=spec.transport.mtu_bytes, cc=cc,
            send_link=bottleneck, return_prop_s=prop_s, rto_s=rto_s,
        )

    receiver = Receiver(env, senders, return_prop_s=prop_s)
    bottleneck.next_handler = receiver.receive

    # Run with packet/time bound
    bound_hit = "all_done"

    def packet_watchdog():
        while True:
            yield env.timeout(0.1)
            total_sent = sum(s.stats.packets_sent for s in senders.values())
            if total_sent >= max_packets:
                # Stop everyone
                for s in senders.values():
                    if not s.done_event.triggered:
                        s.done_event.succeed()
                return
    env.process(packet_watchdog())

    env.run(until=max_sim_time)

    if env.now >= max_sim_time - 1e-9:
        if all(s.done_event.triggered for s in senders.values()):
            bound_hit = "all_done"
        else:
            bound_hit = "time"
    total_packets = sum(s.stats.packets_sent + s.stats.packets_retransmitted
                        for s in senders.values())
    if total_packets >= max_packets:
        bound_hit = "packets"

    return SimResult(
        flows={fid: s.stats for fid, s in senders.items()},
        queue_history=bottleneck.history,
        sim_time_s=env.now,
        total_packets=total_packets,
        total_drops=bottleneck.dropped,
        bound_hit=bound_hit,
    )
