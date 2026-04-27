"""Streamlit entrypoint for the cross-layer network latency simulator.

Run from repo root:
    streamlit run app.py

Pages live in `pages/` and are auto-discovered by Streamlit.
"""

import streamlit as st

st.set_page_config(
    page_title="Latency Simulator - ITSC 6166",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Cross-Layer Network Latency Simulator")
st.caption("ITSC 6166 - UNC Charlotte - Spring 2026 - "
           "Mahmood Kidwai & Nicholas O'Brien-Pifer")

st.markdown(
    """
This simulator demonstrates how **topology, routing, transport, and congestion control**
interact to produce end-to-end latency in real-time distributed systems.

> *Physical distance dominates absolute latency, but congestion control and buffer
> management enable up to 100x tail-latency reductions.*
> &mdash; Final Literature Review, Section 5

### Pages
- **1. Sandbox** &mdash; live sliders + literature presets, latency decomposition.
- **2. Reproductions** &mdash; replay findings from CONGA, DRILL, BBR, DCTCP, QUIC, CoDel, Homa. *(Phase 2+)*
- **3. Sensitivity** &mdash; *which factor dominates latency?* tornado + Sobol indices. *(Phase 4)*
- **4. Compare** &mdash; side-by-side scenario diff. *(Phase 4)*
- **5. Stress** &mdash; incast, load sweeps, loss injection. *(Phase 5)*

### Modeling tiers
1. **Analytical** &mdash; closed-form M/G/1 queueing + behavioral CC surrogates. Sub-ms response.
2. **Discrete-event (SimPy)** &mdash; per-packet simulation for marquee scenarios. *(Phase 2)*
3. **Monte Carlo / Sobol** &mdash; OFAT + variance decomposition over the analytical engine. *(Phase 4)*

See `ASSUMPTIONS.md` for honesty disclosures about what is modeled, abstracted, and
explicitly out of scope.

---
**Pick a page from the sidebar to start.**
"""
)
