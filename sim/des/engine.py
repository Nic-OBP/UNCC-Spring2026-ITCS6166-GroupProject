"""DES core types: Packet, FlowStats, SimResult.

The simulator runs SimPy events. Each `Packet` is a small dataclass passed by
reference between sender, link, and receiver. Per-flow state lives in
`FlowStats`; the aggregated run output is `SimResult`.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Packet:
    flow_id: int
    seq: int
    size_bytes: int
    sent_at: float
    ecn: bool = False
    is_ack: bool = False


@dataclass
class FlowStats:
    flow_id: int
    started_at: float
    bytes_total: int
    completed_at: Optional[float] = None
    bytes_acked: int = 0
    packets_sent: int = 0
    packets_retransmitted: int = 0
    packets_acked: int = 0
    rtt_samples: list[float] = field(default_factory=list)
    cwnd_history: list[tuple[float, float]] = field(default_factory=list)

    @property
    def fct_s(self) -> Optional[float]:
        if self.completed_at is None:
            return None
        return self.completed_at - self.started_at

    @property
    def fct_ms(self) -> Optional[float]:
        return None if self.fct_s is None else self.fct_s * 1000.0


@dataclass
class SimResult:
    flows: dict[int, FlowStats]
    queue_history: list[tuple[float, int]]
    sim_time_s: float
    total_packets: int
    total_drops: int
    bound_hit: str  # 'time', 'all_done', or 'packets'

    def fct_ms_list(self) -> list[float]:
        return [f.fct_ms for f in self.flows.values() if f.fct_ms is not None]

    def rtt_samples_ms(self) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for f in self.flows.values():
            t = f.started_at
            for rtt in f.rtt_samples:
                out.append((t, rtt * 1000.0))
                t += rtt
        return out
