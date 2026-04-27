"""DCTCP congestion control: ECN-based with alpha smoothing.

Per the DCTCP paper:
    alpha = (1 - g) * alpha + g * F      where F is the fraction of marked
                                          ACKs in the previous RTT window.
    On any RTT containing marks: cwnd = cwnd * (1 - alpha/2).
    Otherwise: additive increase per ACK (Reno-style).

Falls back to halving cwnd on loss (not the headline behavior; ECN should
prevent loss in normal operation).
"""

from sim.congestion.base import CongestionControl


class DCTCPCC(CongestionControl):
    def __init__(self, mss: int = 1500, initial_cwnd_packets: int = 10,
                 g: float = 0.0625):
        self.mss = mss
        self.cwnd_bytes = float(initial_cwnd_packets * mss)
        self.alpha = 0.0
        self.g = g
        self.acked_in_window = 0
        self.marked_in_window = 0
        self.window_start = 0.0
        self.last_window_rtt = 0.0

    def on_ack(self, bytes_acked, ecn_echo, rtt_s, now):
        self.acked_in_window += 1
        if ecn_echo:
            self.marked_in_window += 1
        if self.last_window_rtt == 0.0:
            self.last_window_rtt = max(rtt_s, 1e-4)
            self.window_start = now
        # Close the per-RTT window
        if now - self.window_start >= self.last_window_rtt:
            if self.acked_in_window > 0:
                F = self.marked_in_window / self.acked_in_window
                self.alpha = (1.0 - self.g) * self.alpha + self.g * F
                if self.marked_in_window > 0:
                    self.cwnd_bytes *= (1.0 - self.alpha / 2.0)
                    self.cwnd_bytes = max(2.0 * self.mss, self.cwnd_bytes)
            self.acked_in_window = 0
            self.marked_in_window = 0
            self.window_start = now
            self.last_window_rtt = max(rtt_s, 1e-4)
        # Additive increase per ACK
        self.cwnd_bytes += self.mss * self.mss / max(1.0, self.cwnd_bytes)

    def on_loss(self, now):
        self.cwnd_bytes = max(2.0 * self.mss, self.cwnd_bytes * 0.5)
