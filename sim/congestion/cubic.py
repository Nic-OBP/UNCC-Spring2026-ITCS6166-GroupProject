"""TCP CUBIC congestion control (simplified).

Window growth follows the cubic curve W(t) = C(t-K)^3 + W_max with
W_max = cwnd at last loss event, K = (W_max * (1-beta) / C)^(1/3).
On loss: cwnd = cwnd * beta. Slow-start until ssthresh is set.

Behavioral fidelity to RFC 8312 is moderate; HyStart++ and friendly mode are
not implemented. Sufficient to demonstrate the lit-review claim that CUBIC
fills buffers (bufferbloat) at high utilization.
"""

from sim.congestion.base import CongestionControl


class CubicCC(CongestionControl):
    def __init__(self, mss: int = 1500, initial_cwnd_packets: int = 10,
                 beta: float = 0.7, c_const: float = 0.4):
        self.mss = mss
        self.cwnd_bytes = float(initial_cwnd_packets * mss)
        self.ssthresh = float("inf")
        self.beta = beta
        self.C = c_const
        self.W_max_pkts = 0.0
        self.t_last_loss = 0.0
        self.in_slow_start = True

    def on_ack(self, bytes_acked, ecn_echo, rtt_s, now):
        if self.in_slow_start and self.cwnd_bytes < self.ssthresh:
            self.cwnd_bytes += bytes_acked
            return
        # Cubic phase
        K = (self.W_max_pkts * (1.0 - self.beta) / self.C) ** (1.0 / 3.0) \
            if self.W_max_pkts > 0 else 0.0
        t = max(0.0, now - self.t_last_loss)
        target_pkts = self.C * (t - K) ** 3 + self.W_max_pkts
        target_bytes = target_pkts * self.mss
        cwnd_pkts = self.cwnd_bytes / self.mss
        if target_bytes > self.cwnd_bytes:
            self.cwnd_bytes += (target_bytes - self.cwnd_bytes) / max(1.0, cwnd_pkts)
        else:
            # Reno-friendly increase
            self.cwnd_bytes += self.mss * self.mss / max(1.0, self.cwnd_bytes)

    def on_loss(self, now):
        self.W_max_pkts = self.cwnd_bytes / self.mss
        self.cwnd_bytes = max(2.0 * self.mss, self.cwnd_bytes * self.beta)
        self.ssthresh = self.cwnd_bytes
        self.t_last_loss = now
        self.in_slow_start = False
