"""Reproduce every literature anchor and print PASS/FAIL within tolerance.

Usage:
    python scripts/reproduce_all.py
"""

from __future__ import annotations

import statistics
import sys

# Path tweak so the script runs from anywhere
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from rich.console import Console
from rich.table import Table

from sim import constants as C
from sim.analytical import compute
from sim.des import run_des
from sim.scenarios.reproductions import (
    bufferbloat_bbr,
    bufferbloat_cubic,
    bufferbloat_dctcp,
    codel_capped,
    incast_cubic,
    incast_dctcp,
)


def _ratio_of_med(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return float("nan")
    return statistics.median(a) / max(1e-12, statistics.median(b))


def _peak_q(res) -> int:
    return max((q for _, q in res.queue_history), default=0)


def main() -> int:
    console = Console()
    table = Table(title="Lit-review anchor reproductions")
    table.add_column("#", style="dim", width=3)
    table.add_column("Anchor", style="cyan", no_wrap=True)
    table.add_column("Lit value")
    table.add_column("Sim value")
    table.add_column("Tolerance / criterion", style="dim")
    table.add_column("Result", style="bold")

    rows: list[tuple[str, str, str, str, bool]] = []

    # ---- Anchor 1: transcontinental propagation floor ----
    sim_owd = C.fiber_propagation_delay_ms(4000.0)
    ok = abs(sim_owd - 20.2) < 1.0
    rows.append(("Transcontinental OWD (4000 km, fiber)", "~20.2 ms",
                 f"{sim_owd:.2f} ms", "+/- 1 ms", ok))

    # ---- Anchor 2: CUBIC bufferbloat (peak queue near buffer cap) ----
    res = run_des(bufferbloat_cubic(), max_sim_time=4.0)
    peak_kb = _peak_q(res) / 1000.0
    ok = peak_kb > 500  # buffer is 1000 KB; CUBIC should fill majority
    rows.append(("CUBIC fills buffer (1 MB)", "approx full",
                 f"{peak_kb:.0f} KB peak", ">500 KB", ok))

    # ---- Anchor 3: DCTCP small standing queue (90% reduction vs TCP) ----
    res_d = run_des(bufferbloat_dctcp(), max_sim_time=4.0)
    res_c = run_des(bufferbloat_cubic(), max_sim_time=4.0)
    avg_d = statistics.mean(q for _, q in res_d.queue_history) / 1000.0
    avg_c = statistics.mean(q for _, q in res_c.queue_history) / 1000.0
    reduction = 1.0 - avg_d / max(1e-9, avg_c)
    ok = reduction > 0.85
    rows.append(("DCTCP avg queue reduction vs CUBIC", "~90%",
                 f"{reduction*100:.1f}%", ">85%", ok))

    # ---- Anchor 4: BBR keeps RTT near minRTT ----
    res_b = run_des(bufferbloat_bbr(), max_sim_time=4.0)
    rtt_b = [r * 1000 for f in res_b.flows.values() for r in f.rtt_samples]
    rtt_c = [r * 1000 for f in res_c.flows.values() for r in f.rtt_samples]
    if rtt_b and rtt_c:
        rtt_red = 1.0 - statistics.mean(rtt_b) / max(1e-9, statistics.mean(rtt_c))
        ok = rtt_red > 0.30
        rows.append(("BBR mean-RTT reduction vs CUBIC", ">30% (lit: 53% YouTube)",
                     f"{rtt_red*100:.1f}%", ">30%", ok))
    else:
        rows.append(("BBR mean-RTT reduction vs CUBIC", "N/A", "no samples",
                     ">30%", False))

    # ---- Anchor 5: CoDel caps queue meaningfully below tail-drop ----
    res_codel = run_des(codel_capped(), max_sim_time=4.0)
    avg_cd = statistics.mean(q for _, q in res_codel.queue_history) / 1000.0
    cap_ok = avg_cd < avg_c * 0.5
    rows.append(("CoDel avg queue vs Tail-Drop CUBIC", ">50% reduction",
                 f"{avg_cd:.1f} KB vs {avg_c:.1f} KB",
                 ">50% reduction", cap_ok))

    # ---- Anchor 6: DCTCP incast - no drops + better tail vs CUBIC ----
    res_ic = run_des(incast_cubic(), max_sim_time=2.0)
    res_id = run_des(incast_dctcp(), max_sim_time=2.0)
    fcts_c = sorted(f.fct_ms for f in res_ic.flows.values() if f.fct_ms is not None)
    fcts_d = sorted(f.fct_ms for f in res_id.flows.values() if f.fct_ms is not None)
    if fcts_c and fcts_d:
        p99_c = fcts_c[int(0.99 * (len(fcts_c) - 1))]
        p99_d = fcts_d[int(0.99 * (len(fcts_d) - 1))]
        ok = p99_d < p99_c
        rows.append(("DCTCP P99 FCT < CUBIC (incast)", "DCTCP wins",
                     f"DCTCP {p99_d:.2f} ms vs CUBIC {p99_c:.2f} ms",
                     "DCTCP < CUBIC", ok))
    else:
        rows.append(("DCTCP P99 FCT < CUBIC (incast)", "N/A", "no fcts",
                     "DCTCP < CUBIC", False))

    # ---- Anchor 7: QUIC 0-RTT has zero handshake (analytical) ----
    from sim.spec import (ScenarioSpec, TransportSpec)
    quic = ScenarioSpec(transport=TransportSpec(kind="quic", use_tls=True, use_0rtt=True))
    tcp = ScenarioSpec(transport=TransportSpec(kind="tcp", use_tls=True))
    bq = compute(quic)
    bt = compute(tcp)
    ok = bq.handshake_ms == 0.0 and bt.handshake_ms > 0.0
    rows.append(("QUIC 0-RTT eliminates handshake",
                 "0 RTT vs 3 RTT (TCP+TLS)",
                 f"QUIC {bq.handshake_ms:.2f} ms vs TCP {bt.handshake_ms:.2f} ms",
                 "QUIC=0, TCP>0", ok))

    # Render
    for i, (anchor, lit, sim, tol, ok) in enumerate(rows, 1):
        marker = "[green]PASS[/green]" if ok else "[red]FAIL[/red]"
        table.add_row(str(i), anchor, lit, sim, tol, marker)
    console.print(table)

    n_pass = sum(1 for *_, ok in rows if ok)
    n_total = len(rows)
    color = "green" if n_pass == n_total else ("yellow" if n_pass >= n_total - 1 else "red")
    console.print(f"\n[{color}]{n_pass} / {n_total} anchors reproduced within tolerance.[/{color}]")
    return 0 if n_pass == n_total else 1


if __name__ == "__main__":
    raise SystemExit(main())
