"""Unidirectional link with bandwidth, propagation, bounded buffer, and AQM."""

import simpy

from sim.aqm.base import AQM, Decision
from sim.des.engine import Packet


class Link:
    def __init__(self, env: simpy.Environment, name: str, bw_bps: float,
                 prop_s: float, buffer_bytes: int, aqm: AQM):
        self.env = env
        self.name = name
        self.bw_bps = bw_bps
        self.prop_s = prop_s
        self.buffer_bytes = buffer_bytes
        self.aqm = aqm
        self.store = simpy.Store(env)
        self.bytes_buffered = 0
        self.dropped = 0
        self.history: list[tuple[float, int]] = [(0.0, 0)]
        self.next_handler = None  # set by builder
        env.process(self._tx_loop())

    def send(self, pkt: Packet) -> bool:
        decision = self.aqm.on_arrival(pkt.size_bytes, self.bytes_buffered,
                                       self.buffer_bytes)
        if decision == Decision.DROP:
            self.dropped += 1
            return False
        if decision == Decision.MARK:
            pkt.ecn = True
        self.store.put((pkt, self.env.now))
        self.bytes_buffered += pkt.size_bytes
        self.history.append((self.env.now, self.bytes_buffered))
        return True

    def _tx_loop(self):
        while True:
            pkt, enq_t = yield self.store.get()
            sojourn = self.env.now - enq_t
            decision = self.aqm.on_dequeue(pkt, sojourn)
            if decision == Decision.DROP:
                self.bytes_buffered -= pkt.size_bytes
                self.dropped += 1
                self.history.append((self.env.now, self.bytes_buffered))
                continue
            yield self.env.timeout(pkt.size_bytes * 8 / self.bw_bps)
            self.bytes_buffered -= pkt.size_bytes
            self.history.append((self.env.now, self.bytes_buffered))
            self.env.process(self._deliver(pkt))

    def _deliver(self, pkt):
        yield self.env.timeout(self.prop_s)
        if self.next_handler is not None:
            self.next_handler(pkt)
