# Demo Script — Live in-class walkthrough

**Target runtime: 8 minutes.** Maps to the existing 21-slide deck so the
simulator narrative tracks the talk.

Pre-flight (do these before walking in):

1. `streamlit run app.py` from the repo root.
2. `python scripts/precompute_cache.py` (Phase 3+) — populates `data/cache/`
   with the heavy DES runs so reproduction tabs are instant.
3. Two browser windows: simulator at `localhost:8501` and the slide deck.
4. Test sound off; close other tabs (Streamlit reruns are CPU-bound).

---

## Beat 1 — The thesis (slides 1–3, 0:00–1:00)

Open on the **landing page**. Read the headline pull-quote out loud:
*"Physical distance dominates absolute latency, but congestion control and
buffer management enable up to 100× tail-latency reductions."*

Click into **Sandbox**.

> "Every parameter you see here is a real engineering knob. The four sections
> in the sidebar — topology, routing, transport, congestion — are the four
> chapters of our literature review. We'll watch them compose."

## Beat 2 — Physics floor (slides 4–5, 1:00–2:00)

In the Sandbox, set:
- Preset: *WAN Modern (Fiber + QUIC 0-RTT + BBR + CoDel)*
- Distance slider: drag from 100 km → 12,000 km

Point to the propagation bar growing.

> "Light travels at two-thirds of c in fiber. That's 20 ms each way for a
> transcontinental link. No software optimization gets below this. This is the
> bar that says 'physics.'"

## Beat 3 — Topology choice (slides 6–7, 2:00–3:00)

Switch topology dropdown: `wan_backbone` → `edge_cdn`.

> "Edge CDNs don't beat physics — they shorten the path. Watch the
> propagation bar collapse. This is what Cloudflare and Akamai sell."

Then switch to `clos` (datacenter).

> "And here's the same diagram inside a single building. Sub-millisecond
> propagation. The remaining latency must come from somewhere else."

## Beat 4 — Routing under asymmetry (slides 8–9, 3:00–4:00)

Stay on Clos. Set:
- Asymmetry slider: 0.5
- Routing: ECMP

Note the queueing bar.

Now switch routing → CONGA → DRILL and watch queueing shrink.

> "Same topology, same load. Static ECMP collisions blow up queueing. CONGA
> watches leaf-to-leaf congestion. DRILL rebalances per packet. This is the
> CONGA paper's headline 5×, in a slider."

## Beat 5 — Transport HOL under loss (slides 10–11, 4:00–5:00)

Switch topology back to `wan_backbone`. Set:
- Transport: TCP
- Loss rate: 0.05

Note retransmit bar.

Now switch Transport → QUIC, set 0-RTT and 8 streams.

> "TCP head-of-line blocking turns one lost packet into a stalled stream.
> QUIC isolates streams; multiplex eight of them and the per-stream penalty
> divides. Plus the handshake bar collapses to zero with 0-RTT — which is
> 88% of desktop QUIC traffic per the Google paper."

## Beat 6 — The headline: CC + buffer (slides 12–13, 5:00–6:00)

Switch topology to `wan_backbone`, set utilization to 0.9, buffer to 5000 KB.

Cycle CC: cubic → dctcp → bbr → homa.

> "This is the headline finding. Same physical link, same load, four
> congestion controllers. CUBIC fills the buffer — bufferbloat. DCTCP keeps
> a thin standing queue using ECN. BBR targets bandwidth-delay product. Homa
> uses receiver-driven priorities. The queueing bar moves by orders of
> magnitude — and so does total latency."

Toggle AQM: tail-drop → CoDel.

> "And CoDel caps the sojourn time regardless of which CC you picked.
> 2.7 ms median in the original paper. We can see that here."

## Beat 7 — Reproductions (slide 14: GitHub link, 6:00–6:30)

Open **Reproductions** page. Click through 1–2 tabs (DCTCP incast, BBR
bufferbloat) showing the per-flow CDF / queue evolution timeseries. *(Phase 2+.)*

> "These aren't synthetic. The simulator runs an actual SimPy discrete-event
> packet model and reproduces the published numbers within tolerance."

## Beat 8 — Sensitivity (slides 15–17 cross-layer, 6:30–7:30)

Open **Sensitivity** page. Show the tornado chart: longest bar wins.

> "We asked our simulator: across realistic WAN scenarios, which factor
> contributes the most variance to total latency? Answer: [insert tornado
> result]. This is the academic deliverable: not just modeling, but ranking."

## Beat 9 — Honest closing (slide 18 challenges, 7:30–8:00)

Open **ASSUMPTIONS.md** in a tab.

> "We have a long list of things this simulator does not model. The CC
> behaviors are surrogates calibrated to literature, not RFC-faithful state
> machines for everything. The DES engine is bounded for runtime. We're
> honest about it. Questions?"

---

## Backup plan if something breaks

- **Streamlit hangs**: refresh the page; the analytical engine is stateless.
- **Reproduction tab errors**: fall back to Sandbox + Compare; show the lit
  numbers in `docs/lit_review_anchors.md` directly.
- **Sensitivity page slow**: it precomputes from cache; if cache is stale,
  re-run `python scripts/precompute_cache.py` before the talk.
- **Demo machine offline**: pre-record a screen capture of each beat.

## Slide-to-page map (cheat sheet)

| Slides | Page | Action |
|---|---|---|
| 1–3 | Landing | Read pull-quote |
| 4–5 | Sandbox | Drag distance |
| 6–7 | Sandbox | Switch topology |
| 8–9 | Sandbox | Asymmetry + routing |
| 10–11 | Sandbox | Loss + transport + 0-RTT |
| 12–13 | Sandbox | CC + AQM cycle |
| 14 | Browser | Show GitHub repo |
| 15–17 | Sensitivity | Tornado chart |
| 18 | ASSUMPTIONS.md | Limitations |
