# Slide-to-Simulator Map

How the existing 21-slide presentation deck maps onto pages and actions in the
simulator. See `DEMO_SCRIPT.md` for the timed walkthrough.

| Slide(s) | Topic | Simulator page | Action |
|---|---|---|---|
| 1 (Title) | — | Landing | Open `localhost:8501`; read pull-quote |
| 2 (Motivation) | Real-time apps demand low latency | Landing | — |
| 3 (Problem) | No unified analysis across layers | Landing | — |
| 4 (Proposal) | Lit-survey synthesis | Landing | — |
| 5 (Works) | Transition | — | — |
| 6 (CC & Buffering) | CUBIC bufferbloat, BBR, Homa | Reproductions → Bufferbloat tab | Run; show CUBIC vs DCTCP vs BBR queue evolution |
| 7 (CC continued) | CoDel, FQ-CoDel | Reproductions → CoDel vs Tail-Drop tab | Toggle AQM; show queue cap |
| 8 (Routing) | ECMP / CONGA / DRILL | Reproductions → CONGA asymmetry tab | Drag asymmetry slider; compare strategies |
| 9 (Routing cont.) | RSIR, LARAC | Sandbox → routing dropdown | Switch routing under asymmetry |
| 10 (Transport: TCP vs UDP) | Reliability vs latency | Sandbox → transport dropdown | TCP → UDP → QUIC, watch handshake bar |
| 11 (TCP/UDP cont. + QUIC) | 0-RTT, TFO, HOL | Reproductions → QUIC HOL tab | Sweep loss; compare stream counts |
| 12 (Physical distance) | Speed of light, edge | Sandbox → distance slider | Drag 100km → 12000km |
| 13 (Topology cont.) | Topology effects | Sandbox → topology dropdown | wan_backbone → edge_cdn → clos |
| 14 (GitHub link) | Code repo | Browser | Switch to GitHub URL |
| 15 (Demo approach) | Sim concept | Sensitivity | Open page, frame the question |
| 16 (Demo results) | Pass/fail or metrics | Sensitivity → tornado | Show top contributor |
| 17 (Our experience) | Reflection | Reproductions | Pick the most visually striking tab |
| 18 (Challenges) | Quality of works | ASSUMPTIONS.md | Open in tab; acknowledge limits |
| 19 (Team contributions) | Roles | — | — |
| 20 (Next steps) | WAN trial, multi-density | Sensitivity → Sobol | Show interaction effects (ST > S1) |
| 21 (Q&A) | — | Sandbox | Leave open; take audience parameters |
