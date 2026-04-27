"""Sender / Receiver hosts.

Sender: window-based, cumulative-ACK, RTO-based loss detection.
Receiver: cumulative-ack, instantaneous ECN echo, ACK delivered after
return propagation (no queueing on the reverse path - simplification).
"""

import math

import simpy

from sim.congestion.base import CongestionControl
from sim.des.engine import FlowStats, Packet
from sim.des.links import Link


class TCPSender:
    def __init__(self, env: simpy.Environment, flow_id: int, total_bytes: int,
                 mss: int, cc: CongestionControl, send_link: Link,
                 return_prop_s: float, rto_s: float = 0.2):
        self.env = env
        self.flow_id = flow_id
        self.total_bytes = total_bytes
        self.mss = mss
        self.cc = cc
        self.send_link = send_link
        self.return_prop_s = return_prop_s
        self.rto_s = rto_s
        self.n_packets = max(1, math.ceil(total_bytes / mss))
        self.next_seq = 0
        self.highest_ack = -1
        self.in_flight: dict[int, float] = {}
        self.stats = FlowStats(flow_id=flow_id, started_at=env.now,
                               bytes_total=total_bytes)
        self.window_event = env.event()
        self.done_event = env.event()
        env.process(self._send_loop())
        env.process(self._timeout_loop())

    def _bytes_in_flight(self) -> int:
        return len(self.in_flight) * self.mss

    def _send_loop(self):
        while not self.done_event.triggered:
            if self.next_seq >= self.n_packets:
                # All initial sends done; wait for completion or timeouts
                yield self.done_event | self.env.timeout(self.rto_s)
                if self.done_event.triggered:
                    return
                continue
            # Wait for window
            while (not self.done_event.triggered
                   and self._bytes_in_flight() + self.mss > self.cc.cwnd_bytes):
                yield self.window_event | self.env.timeout(self.rto_s)
                self.window_event = self.env.event()
            if self.done_event.triggered:
                return
            pkt = Packet(flow_id=self.flow_id, seq=self.next_seq,
                         size_bytes=self.mss, sent_at=self.env.now)
            self.in_flight[self.next_seq] = self.env.now
            self.send_link.send(pkt)
            self.stats.packets_sent += 1
            self.stats.cwnd_history.append((self.env.now, self.cc.cwnd_bytes))
            self.next_seq += 1

    def on_ack(self, ack_seq: int, ack_ecn: bool):
        if ack_seq <= self.highest_ack:
            return
        # Compute RTT for the freshly-acked seq if we have its sent time
        if ack_seq in self.in_flight:
            rtt = self.env.now - self.in_flight[ack_seq]
            self.stats.rtt_samples.append(rtt)
            self.cc.on_ack(self.mss, ack_ecn, rtt, self.env.now)
        self.highest_ack = ack_seq
        # Free in-flight for everything <= ack_seq
        for k in list(self.in_flight.keys()):
            if k <= ack_seq:
                del self.in_flight[k]
        self.stats.bytes_acked = min(self.total_bytes, (ack_seq + 1) * self.mss)
        self.stats.packets_acked = ack_seq + 1
        if ack_seq >= self.n_packets - 1 and not self.done_event.triggered:
            self.stats.completed_at = self.env.now
            self.done_event.succeed()
            return
        if not self.window_event.triggered:
            self.window_event.succeed()

    def _timeout_loop(self):
        while not self.done_event.triggered:
            yield self.env.timeout(max(self.rto_s / 4.0, 1e-4))
            if self.done_event.triggered:
                return
            now = self.env.now
            timed_out = [seq for seq, t in self.in_flight.items()
                         if now - t > self.rto_s]
            if timed_out:
                self.cc.on_loss(now)
                for seq in timed_out:
                    pkt = Packet(flow_id=self.flow_id, seq=seq,
                                 size_bytes=self.mss, sent_at=now)
                    self.in_flight[seq] = now
                    self.send_link.send(pkt)
                    self.stats.packets_retransmitted += 1
                if not self.window_event.triggered:
                    self.window_event.succeed()


class Receiver:
    """Cumulative-ack receiver. ACKs travel back over a fixed return prop delay."""

    def __init__(self, env: simpy.Environment, sender_table: dict[int, TCPSender],
                 return_prop_s: float):
        self.env = env
        self.senders = sender_table
        self.return_prop_s = return_prop_s
        self.received: dict[int, set[int]] = {}
        self.cum_ack: dict[int, int] = {}

    def receive(self, pkt: Packet):
        seqs = self.received.setdefault(pkt.flow_id, set())
        seqs.add(pkt.seq)
        # Advance cumulative ack
        ack = self.cum_ack.get(pkt.flow_id, -1)
        while ack + 1 in seqs:
            ack += 1
        self.cum_ack[pkt.flow_id] = ack
        sender = self.senders.get(pkt.flow_id)
        if sender is not None:
            self.env.process(self._send_ack(sender, ack, pkt.ecn))

    def _send_ack(self, sender, ack_seq, ack_ecn):
        yield self.env.timeout(self.return_prop_s)
        sender.on_ack(ack_seq, ack_ecn)
