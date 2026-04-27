"""Congestion control abstract base class.

cwnd_bytes is the only exposed state; the runner reads it on every send to decide
whether the window is open. on_ack / on_loss are called from the sender.
"""

from abc import ABC, abstractmethod


class CongestionControl(ABC):
    cwnd_bytes: float

    @abstractmethod
    def on_ack(self, bytes_acked: int, ecn_echo: bool, rtt_s: float, now: float) -> None:
        ...

    @abstractmethod
    def on_loss(self, now: float) -> None:
        ...
