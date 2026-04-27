"""Closed-form queueing models — used by the analytical engine for slider-responsive
estimates. All times are in seconds unless otherwise noted.
"""


def mm1_mean_wait_s(lambda_pps: float, mu_pps: float) -> float:
    """M/M/1 mean waiting time in queue."""
    if lambda_pps <= 0 or mu_pps <= 0:
        return 0.0
    rho = lambda_pps / mu_pps
    if rho >= 1.0:
        return float("inf")
    return rho / (mu_pps * (1.0 - rho))


def pk_mean_wait_s(lambda_pps: float, mu_pps: float, cv2_service: float = 1.0) -> float:
    """Pollaczek-Khinchine mean waiting time. cv2=1 reduces to M/M/1; cv2=0 gives M/D/1."""
    if lambda_pps <= 0 or mu_pps <= 0:
        return 0.0
    rho = lambda_pps / mu_pps
    if rho >= 1.0:
        return float("inf")
    service_time = 1.0 / mu_pps
    return (rho * service_time * (1.0 + cv2_service)) / (2.0 * (1.0 - rho))


def queue_delay_at_utilization_ms(utilization: float, link_bw_bps: float,
                                  mtu_bytes: int = 1500,
                                  cv2_service: float = 1.0) -> float:
    """Queue waiting delay (ms) at the given utilization, using M/G/1.

    utilization >= 1 returns a saturated proxy bounded by buffer fill time.
    """
    if utilization <= 0 or link_bw_bps <= 0:
        return 0.0
    if utilization >= 0.999:
        return 1000.0
    pkt_bits = mtu_bytes * 8
    mu = link_bw_bps / pkt_bits
    lam = utilization * mu
    return pk_mean_wait_s(lam, mu, cv2_service) * 1000.0


def buffer_bloat_delay_ms(buffer_bytes: int, link_bw_bps: float) -> float:
    """Worst-case standing queue delay if a loss-based CC fills the buffer."""
    if link_bw_bps <= 0 or buffer_bytes <= 0:
        return 0.0
    return (buffer_bytes * 8 / link_bw_bps) * 1000.0
