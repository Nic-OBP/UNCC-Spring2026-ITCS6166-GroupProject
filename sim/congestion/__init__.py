from sim.congestion.base import CongestionControl
from sim.congestion.bbr import BBRCC
from sim.congestion.cubic import CubicCC
from sim.congestion.dctcp import DCTCPCC

CC_REGISTRY = {
    "reno": CubicCC,
    "cubic": CubicCC,
    "dctcp": DCTCPCC,
    "bbr": BBRCC,
}

__all__ = ["CongestionControl", "CubicCC", "DCTCPCC", "BBRCC", "CC_REGISTRY"]
