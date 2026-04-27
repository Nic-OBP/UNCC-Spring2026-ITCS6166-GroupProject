"""Closed-form TCP throughput and connection-overhead models."""

import math

from sim import constants as C


def mathis_throughput_bps(mss_bytes: int, rtt_s: float, p_loss: float) -> float:
    """Mathis et al. TCP throughput equation under random loss. Returns +inf at p=0."""
    if rtt_s <= 0 or p_loss <= 0:
        return float("inf")
    return (mss_bytes * 8) / (rtt_s * math.sqrt(p_loss))


def slow_start_rtts(bdp_bytes: float,
                    initial_window_bytes: int = C.TCP_INITIAL_WINDOW_BYTES) -> float:
    """RTTs to fill BDP starting from initial window (cwnd doubles per RTT)."""
    if bdp_bytes <= initial_window_bytes:
        return 0.0
    return math.log2(bdp_bytes / initial_window_bytes)


def handshake_overhead_rtts(transport: str, use_tls: bool, use_0rtt: bool) -> float:
    """RTTs of pure connection-setup overhead before first byte of app data flows."""
    if transport == "udp":
        return 0.0
    if transport == "quic":
        return C.QUIC_0RTT_RTTS if use_0rtt else C.QUIC_NEW_RTTS
    if use_tls:
        return C.TCP_TLS12_TOTAL_RTTS
    return C.TCP_HANDSHAKE_RTTS


def hol_blocking_penalty_ms(transport: str, p_loss: float, rto_ms: float,
                            n_streams: int) -> float:
    """Average per-flow ms penalty from head-of-line blocking under loss.

    TCP: every loss stalls the entire stream until retransmission completes.
    QUIC: only the affected stream stalls; with N streams, expected per-stream
          penalty is divided by N.
    UDP: no retransmission and no HOL — return 0 (loss surfaces in the loss metric).
    """
    if p_loss <= 0:
        return 0.0
    if transport == "udp":
        return 0.0
    base = p_loss * rto_ms
    if transport == "quic" and n_streams > 1:
        return base / n_streams
    return base
