# Literature Review Anchors

Every numerical claim from the lit review that the simulator is calibrated to
reproduce, with its source and the simulator's tolerance band.

`scripts/reproduce_all.py` (Phase 3) consumes this table to produce a
PASS/FAIL report for each anchor.

## Topology / Physical Distance

| Anchor | Value | Source | Tolerance | Sim path |
|---|---|---|---|---|
| Transcontinental one-way (4000 km, fiber) | 20.2 ms | Speed-of-light × 0.66 | ±5% | `sim.constants.fiber_propagation_delay_ms(4000)` |
| Infrastructure inflation factor | 3.1× | Bozkurt et al. | qualitative | composition demo |
| Total page-fetch inflation | 36.5× | Bozkurt et al. | qualitative | composition demo |

## Routing

| Anchor | Value | Source | Tolerance | Sim path |
|---|---|---|---|---|
| CONGA vs ECMP FCT under asymmetry | 5× better | CONGA paper | ±50% (mean), order preserved | DES routing/conga, asym=0.5 |
| DRILL vs CONGA mean FCT | 1.3–1.4× better | DRILL paper | order preserved | DES routing/drill |
| DRILL P99.99 reduction in incast | 2.1× | DRILL paper | order preserved | DES incast |
| RSIR mean delay reduction | 35–50% | RSIR paper | qualitative | (out of scope, RL not implemented) |

## Transport

| Anchor | Value | Source | Tolerance | Sim path |
|---|---|---|---|---|
| TCP+TLS handshake overhead | 3 RTT | Lit review | exact | `tcp_models.handshake_overhead_rtts` |
| QUIC 0-RTT new connection | 0 RTT | Lit review | exact | same |
| Cold-HTTP handshake fraction | ~25% | Lit review | qualitative | sandbox demo |
| Google Search QUIC mean reduction (desktop) | 8.0% | QUIC paper | qualitative | sandbox demo |
| Google Search QUIC P99 reduction (desktop) | 16.7% | QUIC paper | qualitative | DES Phase 2 |
| YouTube rebuffer reduction (desktop) | 18.0% | QUIC paper | qualitative | (out of scope, video QoE not modeled) |

## Congestion control & buffer management

| Anchor | Value | Source | Tolerance | Sim path |
|---|---|---|---|---|
| Bufferbloat in residential equipment | up to 1200 ms | Gettys | qualitative | analytical surrogate |
| Datacenter empty-queue RTT | 100–250 µs | Lit review | qualitative | Clos preset |
| Datacenter P99 queuing | 1–14 ms (10% of pkts) | Lit review | DES Phase 2 | DES bufferbloat |
| DCTCP buffer reduction vs TCP | ~90% | DCTCP paper | order preserved | DES Phase 2 incast |
| DCTCP median short-flow FCT | <1 ms (vs TCP 19 ms) | DCTCP paper | ±50% | DES Phase 2 |
| DCTCP Bing query timeout | 1.15% → 0% | DCTCP paper | qualitative | DES Phase 2 |
| CoDel median delay | 2.7 ms | CoDel paper | ±50% | analytical CoDel surrogate |
| BBR throughput vs CUBIC | 2–25× | BBR paper | qualitative | DES Phase 2 |
| BBR YouTube median RTT | -53% global, -80% developing | BBR paper | qualitative | (qualitative demo) |
| BBR multi-flow standing queue | ~2× BDP | Lit review | order preserved | analytical BBR surrogate |
| Homa P99 RTT | <15 µs (10 Gbps, 80% load) | Homa paper | order preserved | DES Phase 3 |
| Homa P99 vs TCP/DCTCP | 7–83× lower | Homa paper | order preserved | DES Phase 3 |
| pFabric switch buffer | ~20 KB/port | pFabric paper | exact (config) | preset only |
| pFabric RTO | 45 µs | pFabric paper | exact (config) | preset only |
