"""Compare page: side-by-side scenario diff."""

import streamlit as st

from sim.analytical import compute
from sim.scenarios import PRESETS
from ui.components.latency_decomp import stacked_bar

st.set_page_config(page_title="Compare", layout="wide")
st.title("Compare scenarios side-by-side")
st.caption("Pick any two literature presets and overlay their latency decomposition. "
           "Custom scenarios from the Sandbox will be available in Phase 4.")

keys = list(PRESETS.keys())
labels = [PRESETS[k].name for k in keys]

c1, c2 = st.columns(2)
with c1:
    a_idx = st.selectbox("Scenario A", range(len(keys)),
                         index=0, format_func=lambda i: labels[i])
with c2:
    b_idx = st.selectbox("Scenario B", range(len(keys)),
                         index=min(1, len(keys) - 1),
                         format_func=lambda i: labels[i])

a_spec = PRESETS[keys[a_idx]]
b_spec = PRESETS[keys[b_idx]]
a_brk = compute(a_spec)
b_brk = compute(b_spec)

m1, m2, m3 = st.columns(3)
m1.metric(a_spec.name, f"{a_brk.total_ms:.2f} ms")
m2.metric(b_spec.name, f"{b_brk.total_ms:.2f} ms")
delta = a_brk.total_ms - b_brk.total_ms
m3.metric("Delta (A - B)", f"{delta:+.2f} ms",
          delta=f"{(delta / max(0.01, b_brk.total_ms)) * 100:+.1f}%")

st.plotly_chart(stacked_bar({a_spec.name: a_brk, b_spec.name: b_brk}),
                use_container_width=True)
