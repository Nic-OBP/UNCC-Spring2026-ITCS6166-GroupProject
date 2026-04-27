# Modeling Assumptions

This document is the academic-integrity backbone of the simulator. It states
exactly what is modeled, what is abstracted, what is calibrated, and what is
explicitly out of scope. If a value here disagrees with the code, the code is
the source of truth and this document is stale — please open an issue.

## Computation tiers

The simulator has three engines that share the same `ScenarioSpec` contract:

| Tier | Where | Use | Source of truth for |
|---|---|---|---|
| **Analytical** | `sim/analytical/` | Slider-responsive UI; mean values | Mean delay decomposition |
| **Discrete-event (DES)** | `sim/des/` (Phase 2+) | Marquee scenarios; per-packet | Tail latency, emergent behavior |
| **Sensitivity** | `sim/sensitivity/` (Phase 4) | OFAT + Sobol over analytical | Factor importance ranking |

The analytical tier returns means; tail behavior comes from DES. Above
utilization 0.95 the analytical tier is unreliable — DES is authoritative.

## Calibrated parameters (anchored to lit review)

- `c_vacuum` = 299,792,458 m/s; fiber velocity factor = 0.66 → `v_fiber` ≈ 198,000 km/s
- Default MTU: 1500 B (WAN), 9000 B (datacenter / Clos)
- TCP+TLS handshake: 3 RTTs of pure overhead (lit review: ~25% of cold-HTTP latency)
- QUIC 0-RTT: 0 RTT; QUIC new connection: 1 RTT
- CoDel target: 5 ms, interval: 100 ms
- DCTCP K threshold: 17% of BDP (mid-range of cited 17–20%)
- Default RTO: 200 ms (WAN); 45 µs (datacenter, per pFabric)
- Per-hop processing: 50 µs default WAN, 1–2 µs default datacenter

Anchor-vs-simulator tolerance bands are documented in
`docs/lit_review_anchors.md` (populated as reproductions land).

## Behavioral surrogates for CC algorithms

The analytical engine does **not** simulate the actual CC state machine. It
applies a *behavioral surrogate* that mimics each algorithm's queueing footprint
as documented in the literature. The DES engine (Phase 2+) implements RFC-style
state machines.

| CC | Analytical surrogate | Source claim |
|---|---|---|
| `cubic` / `reno` | M/G/1 below 80% util; bufferbloat ramp above (queue → buffer/bw) | Lit review: CUBIC fills buffers, ms → hundreds of ms |
| `dctcp` | Standing queue ≈ K · BDP, K = 0.17 | DCTCP paper: ~90% buffer reduction vs TCP |
| `bbr` | Solo: M/G/1; multi-flow: up to 2·BDP | Cited: BBR generates ~2·BDP standing queue under contention |
| `homa` | Half of M/G/1 at 30% effective util | Homa paper: P99 < 15 µs via receiver-driven priorities |
| `none` | M/G/1 baseline | — |

## AQM models

| AQM | Effect |
|---|---|
| `taildrop` | No back-pressure; queue grows to `buffer_bytes`. Loss when full. |
| `codel` | Caps sojourn near `codel_target_ms` regardless of CC choice. |
| `red` | (Phase 3) Probabilistic early drop above min-threshold. |

## Routing load-balance factor

Routing strategy multiplies the bottleneck-link effective utilization based on
topology asymmetry (`asymmetry` ∈ [0,1]):

| Strategy | Multiplier | Rationale |
|---|---|---|
| `shortest_path` | 1 + 0.8·asymmetry | No load-aware behavior |
| `ecmp` | 1 + 0.6·asymmetry | Static hash, vulnerable to collisions |
| `conga` | 1 + 0.2·asymmetry | Leaf-to-leaf congestion table; 5× better than ECMP per CONGA paper |
| `drill` | 1 + 0.1·asymmetry | Per-packet local + power-of-two-choices |

These coefficients are calibrated so that at `asymmetry=0.5, util=0.7`, the
ordering and approximate magnitudes match CONGA/DRILL paper claims. They are
deliberately simple — the DES engine in Phase 3 implements actual flowlet /
per-packet logic.

## What is abstracted (modeled but simplified)

- **Slow start**: collapsed into the handshake budget; RTT ramp not animated.
- **Encryption cost**: counted only as handshake RTTs; per-byte crypto ignored.
- **TLS version**: assumed TLS 1.2 (3 RTT for new TCP+TLS). TLS 1.3 (2 RTT)
  available via `use_0rtt=True` on TCP would not be accurate for TLS 1.3 — that
  is a planned correction.
- **Loss model**: `loss_rate` is treated as i.i.d. per-packet random loss.
  Bursty loss and correlated loss patterns not modeled.
- **Switch silicon**: per-hop processing is a single uniform `proc_us` value.
  Real switches have variable CPU/cut-through behavior.
- **Multi-flow contention**: BBR's queue inflation under contention is a hand-picked
  contention factor, not a competitive-equilibrium calculation.

## What is explicitly NOT modeled

- BGP convergence / routing churn
- MPLS / segment routing
- Wireless / cellular PHY
- TCP option ossification (e.g., TFO middlebox failures — mentioned in lit review
  but not simulated)
- DNS / ARP / address resolution latency
- Application-layer behavior beyond flow size and concurrent stream count
- Multipath TCP (MPTCP)
- Real packet traces (CAIDA, etc.)
- Encryption performance (CPU cost, hardware offload)
- Operating system scheduling jitter / interrupts
- Multi-tenant noisy neighbors

## Bounded simulation runtime

DES runs (Phase 2+) are bounded by `max_packets=200_000` and `max_sim_time=10 s`,
whichever first. This keeps slider response usable and demo runs predictable.
Each scenario reports the bound it hit.

## Validity envelope

- Analytical engine: trustworthy for `utilization < 0.95`. Above that, M/G/1
  diverges; DES is authoritative.
- DES engine: per-packet correct within the assumptions above; tail percentiles
  are estimates over the bounded run, not steady-state.
- Sensitivity engine: rankings are robust to ~10% calibration error on
  surrogate coefficients; absolute dominance percentages are not.

## How to challenge the model

1. Open `tests/test_invariants.py` and add a property test for the behavior you
   doubt. If it fails, the model is wrong.
2. For a specific lit-review claim, add a row to `docs/lit_review_anchors.md`
   and a test in `tests/test_reproductions.py` checking the simulator matches
   within tolerance.
3. If you need RFC-faithful CC behavior, use the DES engine, not the analytical
   surrogate.
