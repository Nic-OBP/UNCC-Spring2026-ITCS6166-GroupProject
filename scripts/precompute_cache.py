"""Pre-warm the DES result cache so the demo is instant.

Runs every reproduction scenario once. Streamlit's `@st.cache_data(persist='disk')`
will pick up the same results on the next streamlit run (keyed by spec hash).

Usage:
    python scripts/precompute_cache.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from rich.console import Console

from sim.des import run_des
from sim.scenarios.reproductions import (
    bufferbloat_bbr,
    bufferbloat_cubic,
    bufferbloat_dctcp,
    codel_capped,
    incast_cubic,
    incast_dctcp,
)


def main() -> int:
    console = Console()
    scenarios = [
        ("bufferbloat CUBIC", bufferbloat_cubic, 5.0),
        ("bufferbloat DCTCP", bufferbloat_dctcp, 5.0),
        ("bufferbloat BBR",   bufferbloat_bbr,   5.0),
        ("CoDel + CUBIC",     codel_capped,      5.0),
        ("incast CUBIC",      incast_cubic,      2.0),
        ("incast DCTCP",      incast_dctcp,      2.0),
    ]

    total = 0.0
    for name, builder, t_max in scenarios:
        spec = builder()
        console.print(f"[cyan]Running[/cyan] {name} (sim cap {t_max:.1f} s)... ",
                      end="")
        t0 = time.time()
        res = run_des(spec, max_sim_time=t_max, max_packets=200_000)
        elapsed = time.time() - t0
        total += elapsed
        n_done = sum(1 for f in res.flows.values() if f.fct_ms is not None)
        console.print(f"[green]done[/green] in {elapsed:.2f} s "
                      f"({res.total_packets} pkts, {res.total_drops} drops, "
                      f"{n_done}/{len(res.flows)} flows finished)")

    console.print(f"\nTotal precompute wall time: [bold]{total:.2f} s[/bold].")
    console.print("Streamlit will reuse these results on next "
                  "[cyan]streamlit run app.py[/cyan].")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
