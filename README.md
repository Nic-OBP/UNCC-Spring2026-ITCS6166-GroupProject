# Cross-Layer Network Latency Simulator

**ITSC 6166 — UNC Charlotte — Spring 2026**
Mahmood Kidwai · Nicholas O'Brien-Pifer

An interactive simulator that demonstrates how four layers of a network design —
**physical topology, routing, transport protocol, and congestion control** — interact
to produce end-to-end latency. Calibrated against the project's literature review
(see `Final_Literature_Review final.docx`).

> *Physical distance dominates absolute latency, but congestion control and buffer
> management enable up to 100× tail-latency reductions.*
> — Final Literature Review, Section 5

## Quick start

```bash
# 1. Create virtualenv (Python 3.11+)
py -3.13 -m venv .venv
.venv\Scripts\activate          # Windows PowerShell / cmd
# source .venv/bin/activate     # macOS / Linux

# 2. Install
pip install -r requirements.txt

# 3. Run
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## What's in the box

| Page | Purpose | Status |
|---|---|---|
| **Sandbox** | Sliders for every layer; live latency decomposition; topology view. | ✅ |
| **Reproductions** | Replays of CONGA, DRILL, BBR, DCTCP, QUIC, CoDel, Homa findings. | ✅ (DES for bufferbloat / incast / CoDel; analytical sweeps for QUIC/CONGA/Homa) |
| **Sensitivity** | "Which factor dominates latency?" — tornado + Sobol indices. | ✅ |
| **Compare** | Side-by-side preset diff with stacked-bar latency overlay. | ✅ |
| **Stress** | Sweep utilization, fan-out, or loss across CC algorithms. | ✅ |

## Architecture

Three computation tiers behind a single `ScenarioSpec` contract
(`sim/spec.py`):

```
                Streamlit UI (pages/)
                       │
       ┌───────────────┼─────────────────┐
       ▼               ▼                 ▼
   Analytical      Cache lookup       DES engine
   (instant)       (precomputed)      (SimPy, on-demand)
   sim/analytical/ sim/cache/         sim/des/
       │               │                 │
       └───── ScenarioSpec ──────────────┘
                       │
            sim/topology/  sim/routing/
            sim/transport/ sim/congestion/  sim/aqm/
                       │
              sim/sensitivity/  ← Monte Carlo / Sobol
```

- **Analytical** drives every slider — closed-form M/G/1 + behavioral CC surrogates
  calibrated to lit-review numbers. Sub-millisecond response.
- **Discrete-event** (SimPy) simulates packets through queues for the marquee
  scenarios (DCTCP incast, BBR bufferbloat, QUIC HOL, CONGA asymmetry, Homa P99,
  CoDel-vs-tail-drop). Bounded by `max_packets=200_000` or `max_sim_time=10 s`.
- **Sensitivity** runs OFAT sweeps + Sobol/LHS over the analytical engine to rank
  which factor contributes most variance to end-to-end latency.

See `ASSUMPTIONS.md` for honesty disclosures about what is modeled, abstracted,
and explicitly out of scope. See `docs/lit_review_anchors.md` for the table of
calibration anchors and tolerance bands.

## Repo layout

```
app.py                     Streamlit entrypoint
pages/                     Streamlit multipage (1_Sandbox.py, 2_Reproductions.py, ...)
sim/
  spec.py                  ScenarioSpec (Topology/Routing/Transport/Congestion/Traffic)
  constants.py             c, fiber VF, MTU defaults, anchor numbers
  topology/builders.py     cloud, edge_cdn, clos, wan_backbone (NetworkX DiGraph)
  routing/                 shortest_path, ecmp, conga, drill
  transport/               tcp, udp, quic
  congestion/              cubic, dctcp, bbr, homa
  aqm/                     taildrop, codel, red
  des/                     SimPy engine, links, queues, hosts, runner
  analytical/              M/G/1 queueing, TCP models, latency decomposition
  sensitivity/             OFAT, Sobol, Pareto frontier
  cache/                   Parquet cache for precomputed runs
  scenarios/               Literature-calibrated presets + reproduction YAMLs
ui/components/             Plotly helpers (latency_decomp, topology_view, ...)
scripts/                   precompute_cache.py, reproduce_all.py, bench.py
tests/                     Property tests (Hypothesis) + reproduction tolerance tests
docs/                      lit_review_anchors.md, slide_to_demo_map.md
data/cache/                Generated; gitignored
```

## Reproducing literature claims

```bash
python scripts/reproduce_all.py
```

Prints a table of every anchor with its literature value, the simulator's
value, and PASS/FAIL within the documented tolerance band. Currently
**7 / 7 anchors pass** (transcontinental propagation, CUBIC bufferbloat,
DCTCP queue reduction, BBR RTT reduction, CoDel cap, DCTCP-vs-CUBIC incast
P99, QUIC 0-RTT handshake elimination). See `docs/lit_review_anchors.md` for
the full table.

## Pre-warming the demo cache

```bash
python scripts/precompute_cache.py
```

Runs every reproduction scenario once (~2 seconds total) and writes results
to disk. Streamlit's `@st.cache_data(persist="disk")` reuses them on the
next `streamlit run`, making the Reproductions page instant during a live
demo.

## Testing

```bash
pytest -q
```

Property tests (Hypothesis) verify engine invariants: latency ≥ propagation
floor, breakdown sums match total, DCTCP queue < CUBIC queue under high load,
QUIC 0-RTT < TCP+TLS handshake, etc. Tests are deliberately light — this is
research code, not a product.

## License

MIT.
