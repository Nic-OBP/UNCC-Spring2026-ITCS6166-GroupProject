"""CoDel AQM: simplified sojourn-based dropper.

Real CoDel maintains a state machine across dequeues. This implementation captures
the headline behavior — caps queue near `target_ms` by dropping at dequeue when
sojourn has exceeded target for an interval. It is not RFC-faithful; the
analytical surrogate in `sim/analytical/decomposition.py` is the canonical model
for CoDel's design point.
"""

from sim.aqm.base import AQM, Decision


class CoDel(AQM):
    def __init__(self, target_ms: float = 5.0, interval_ms: float = 100.0):
        self.target_s = target_ms / 1000.0
        self.interval_s = interval_ms / 1000.0
        self.over_count = 0     # consecutive over-target dequeues
        self.drop_pacer = 0     # counter for drop pacing once dropping

    def on_arrival(self, pkt_size_bytes, bytes_in_queue, capacity_bytes):
        if bytes_in_queue + pkt_size_bytes > capacity_bytes:
            return Decision.DROP
        return Decision.ACCEPT

    def on_dequeue(self, pkt, sojourn_s):
        if sojourn_s < self.target_s:
            self.over_count = 0
            self.drop_pacer = 0
            return Decision.ACCEPT
        self.over_count += 1
        # Need a sustained over-target run before dropping (CoDel's interval gate).
        if self.over_count < 10:
            return Decision.ACCEPT
        # Drop frequency increases with how long we've been over target.
        self.drop_pacer += 1
        drop_every = max(2, int(50 / max(1, self.over_count - 9)))
        if self.drop_pacer % drop_every == 0:
            return Decision.DROP
        return Decision.ACCEPT
