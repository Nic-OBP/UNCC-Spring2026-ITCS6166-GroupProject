"""Physical constants and default network parameters.

Anchor numbers are sourced from the ITSC 6166 literature review (see
`docs/lit_review_anchors.md`). Changing values here changes every engine.
"""

C_VACUUM_MPS = 299_792_458.0
FIBER_VELOCITY_FACTOR = 0.66
V_FIBER_MPS = C_VACUUM_MPS * FIBER_VELOCITY_FACTOR

DEFAULT_MTU_BYTES = 1500
DC_MTU_BYTES = 9000
HEADER_OVERHEAD_BYTES = 40

TCP_HANDSHAKE_RTTS = 1.0
TLS12_HANDSHAKE_RTTS = 2.0
TCP_TLS12_TOTAL_RTTS = 3.0
QUIC_NEW_RTTS = 1.0
QUIC_0RTT_RTTS = 0.0

TCP_INITIAL_WINDOW_BYTES = 10 * 1500

CODEL_TARGET_MS = 5.0
CODEL_INTERVAL_MS = 100.0

DCTCP_K_FRACTION = 0.17

DEFAULT_RTO_MS = 200.0
DC_RTO_US = 45.0

ANCHOR_TRANSCONTINENTAL_OWD_MS = 20.0
ANCHOR_INFRASTRUCTURE_INFLATION = 3.1
ANCHOR_PAGE_FETCH_INFLATION = 36.5


def fiber_propagation_delay_ms(distance_km: float) -> float:
    """Propagation delay in milliseconds for fiber over the given distance (km)."""
    if distance_km <= 0:
        return 0.0
    return (distance_km * 1000.0 / V_FIBER_MPS) * 1000.0
