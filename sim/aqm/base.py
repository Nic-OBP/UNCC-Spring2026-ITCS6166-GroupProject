"""AQM abstract base class. Decisions are returned at arrival and dequeue."""

from abc import ABC, abstractmethod
from enum import Enum


class Decision(Enum):
    ACCEPT = "accept"
    MARK = "mark"
    DROP = "drop"


class AQM(ABC):
    @abstractmethod
    def on_arrival(self, pkt_size_bytes: int, bytes_in_queue: int,
                   capacity_bytes: int) -> Decision:
        ...

    def on_dequeue(self, pkt, sojourn_s: float) -> Decision:
        return Decision.ACCEPT
