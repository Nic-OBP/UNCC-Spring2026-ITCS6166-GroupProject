"""BBR congestion control (simplified v1).

Tracks max bottleneck bandwidth and min RTT; sets cwnd ~= 2 * BDP. Cycles
pacing gain through [1.25, 0.75, 1, 1, 1, 1, 1, 1] in PROBE_BW phase.

Not RFC-faithful (no ProbeRTT, simplified phase transitions). Captures the
headline behavior: BBR holds queue near zero solo, but inflates standing
queue under multi-flow contention (lit-review cited ~2 BDP).
"""

from sim.congestion.base import CongestionControl


class BBRCC(CongestionControl):
    GAIN_TABLE = [1.25, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]

    def __init__(self, mss: int = 1500, initial_cwnd_packets: int = 10):
        self.mss = mss
        self.cwnd_bytes = float(initial_cwnd_packets * mss)
        self.max_bw_bps = 0.0
        self.min_rtt_s = float("inf")
        self.min_rtt_set_at = 0.0
        self.phase = "STARTUP"
        self.cycle_idx = 0
        self.cycle_start = 0.0
        self.startup_full_count = 0
        self.bytes_delivered = 0
        self.last_sample_time = 0.0

    def on_ack(self, bytes_acked, ecn_echo, rtt_s, now):
        self.bytes_delivered += bytes_acked
        # Min RTT (10s expiry)
        if rtt_s < self.min_rtt_s or now - self.min_rtt_set_at > 10.0:
            self.min_rtt_s = rtt_s
            self.min_rtt_set_at = now
        dt = now - self.last_sample_time
        if dt > self.min_rtt_s and self.min_rtt_s < float("inf"):
            sample_bw = (self.bytes_delivered * 8) / dt
            if sample_bw > self.max_bw_bps * 1.05:
                self.max_bw_bps = sample_bw
                self.startup_full_count = 0
            else:
                self.startup_full_count += 1
            self.bytes_delivered = 0
            self.last_sample_time = now
            self._advance_phase(now)
        if self.max_bw_bps > 0 and self.min_rtt_s < float("inf"):
            bdp = self.max_bw_bps * self.min_rtt_s / 8.0
            # This engine doesn't pace; gains > 1 are realized as cwnd headroom.
            if self.phase == "STARTUP":
                # Allow cwnd to inflate during STARTUP to discover bandwidth.
                target = max(self.cwnd_bytes, 1.5 * bdp)
            elif self.phase == "PROBE_BW":
                gain = self.GAIN_TABLE[self.cycle_idx]
                target = max(4.0 * self.mss, gain * bdp)
            else:
                target = max(4.0 * self.mss, 1.0 * bdp)
            self.cwnd_bytes = 0.5 * self.cwnd_bytes + 0.5 * target
        else:
            # No bw estimate yet; slow-start-style growth per ACK.
            self.cwnd_bytes += bytes_acked

    def _advance_phase(self, now):
        if self.phase == "STARTUP" and self.startup_full_count >= 3:
            self.phase = "DRAIN"
            self.cycle_start = now
        elif self.phase == "DRAIN":
            self.phase = "PROBE_BW"
            self.cycle_start = now
        elif self.phase == "PROBE_BW":
            if now - self.cycle_start >= self.min_rtt_s:
                self.cycle_idx = (self.cycle_idx + 1) % len(self.GAIN_TABLE)
                self.cycle_start = now

    def on_loss(self, now):
        # BBR is loss-tolerant; ignore single losses.
        return
