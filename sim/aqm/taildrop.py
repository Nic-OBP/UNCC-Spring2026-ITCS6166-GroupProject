"""Tail-drop AQM with optional ECN marking above K threshold (used by DCTCP)."""

from sim.aqm.base import AQM, Decision


class TailDrop(AQM):
    def __init__(self, ecn_enabled: bool = False, ecn_k_fraction: float = 0.17):
        self.ecn_enabled = ecn_enabled
        self.ecn_k_fraction = ecn_k_fraction

    def on_arrival(self, pkt_size_bytes, bytes_in_queue, capacity_bytes):
        if bytes_in_queue + pkt_size_bytes > capacity_bytes:
            return Decision.DROP
        if self.ecn_enabled:
            k = self.ecn_k_fraction * capacity_bytes
            if bytes_in_queue + pkt_size_bytes > k:
                return Decision.MARK
        return Decision.ACCEPT
