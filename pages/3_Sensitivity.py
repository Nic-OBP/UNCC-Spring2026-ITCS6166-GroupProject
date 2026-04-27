"""Sensitivity analysis: which factor dominates latency? (THESIS deliverable.)"""

import streamlit as st

from sim.scenarios import PRESETS
from sim.sensitivity import (
    DEFAULT_NUMERIC_FACTORS,
    categorical_comparison,
    sobol_analysis,
    tornado,
)
from ui.components.tornado import categorical_bar, sobol_chart, tornado_chart

st.set_page_config(page_title="Sensitivity", layout="wide")
st.title("Which factor dominates latency?")
st.caption("Tornado chart (one-factor-at-a-time sweep) + Sobol indices "
           "(global variance decomposition) over the analytical engine.")


with st.sidebar:
    st.header("Baseline scenario")
    keys = list(PRESETS.keys())
    labels = [PRESETS[k].name for k in keys]
    base_idx = st.selectbox("Preset", range(len(keys)), index=0,
                            format_func=lambda i: labels[i])
    st.caption("Sweeps perturb factors *around* this baseline.")
    st.divider()
    n_sobol = st.slider("Sobol samples (Saltelli base)", 64, 1024, 256, step=64,
                        help="Total runs = N x (num_vars + 2). 256 -> ~2048 runs.")

baseline = PRESETS[keys[base_idx]]

# ------- Tornado -------
st.subheader("1. Tornado chart - one-factor-at-a-time")
rows = tornado(baseline, DEFAULT_NUMERIC_FACTORS)
top = rows[0]
st.markdown(
    f"**Top contributor:** *{top['factor']}* — sweeping it from "
    f"{top['low_value']:.2f} -> {top['high_value']:.2f} moves latency by "
    f"**{top['range_ms']:.2f} ms** "
    f"({top['low_lat_ms']:.2f} -> {top['high_lat_ms']:.2f}). "
    f"Baseline = {top['baseline_ms']:.2f} ms."
)
st.plotly_chart(tornado_chart(rows), use_container_width=True)

with st.expander("Tornado raw data"):
    st.dataframe(rows, use_container_width=True, hide_index=True)

st.divider()

# ------- Categorical -------
st.subheader("2. Categorical comparisons")
st.caption("Latency as we swap one categorical choice at a time, others fixed at baseline.")

c1, c2, c3 = st.columns(3)
with c1:
    st.plotly_chart(categorical_bar(categorical_comparison(baseline, "cc"),
                                    "Congestion control"), use_container_width=True)
with c2:
    st.plotly_chart(categorical_bar(categorical_comparison(baseline, "aqm"),
                                    "AQM"), use_container_width=True)
with c3:
    st.plotly_chart(categorical_bar(categorical_comparison(baseline, "transport"),
                                    "Transport protocol"), use_container_width=True)

c4, c5 = st.columns(2)
with c4:
    st.plotly_chart(categorical_bar(categorical_comparison(baseline, "routing"),
                                    "Routing strategy"), use_container_width=True)
with c5:
    st.plotly_chart(categorical_bar(categorical_comparison(baseline, "topology"),
                                    "Topology kind"), use_container_width=True)

st.divider()

# ------- Sobol -------
st.subheader("3. Sobol indices - global variance decomposition")
st.caption("Six numeric factors are sampled jointly via Saltelli; we then attribute "
           "output variance to each factor (S1) and including its interactions (ST).")

with st.spinner(f"Running Sobol ({n_sobol * 8} model evaluations)..."):
    sob = sobol_analysis(baseline, n_samples=n_sobol)

st.plotly_chart(sobol_chart(sob["S1"], sob["ST"], sob["names"]),
                use_container_width=True)

# Verdict text
top_idx = max(range(len(sob["ST"])), key=lambda i: sob["ST"][i])
top_name = sob["names"][top_idx]
top_st = sob["ST"][top_idx]
top_s1 = sob["S1"][top_idx]
interaction = max(0.0, top_st - top_s1)
st.markdown(
    f"### Verdict\n"
    f"**{top_name}** dominates the latency variance for this baseline: "
    f"total Sobol index ST = **{top_st:.2f}**, first-order S1 = **{top_s1:.2f}**, "
    f"interactions = {interaction:.2f}. "
    f"Output mean across {sob['n_evaluations']} runs: {sob['Y_mean']:.1f} ms "
    f"(stdev {sob['Y_std']:.1f}).\n\n"
    f"*Cross-layer interactions* are visible whenever ST is materially larger "
    f"than S1 - that gap is variance the factor only contributes when other "
    f"factors are also varying. This is the literature review's claim that "
    f"latency compounds across layers."
)

with st.expander("Sobol raw indices"):
    st.dataframe([
        {"Factor": n, "S1": f"{s1:.3f}", "S1 conf": f"+/-{c1:.3f}",
         "ST": f"{st:.3f}", "ST conf": f"+/-{cs:.3f}",
         "Interaction (ST - S1)": f"{max(0, st - s1):.3f}"}
        for n, s1, c1, st, cs in zip(sob["names"], sob["S1"], sob["S1_conf"],
                                     sob["ST"], sob["ST_conf"])
    ], use_container_width=True, hide_index=True)
