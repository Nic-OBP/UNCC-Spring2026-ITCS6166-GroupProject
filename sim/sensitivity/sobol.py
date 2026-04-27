"""Sobol global sensitivity analysis using SALib (Saltelli sampling).

First-order index S1: fraction of output variance attributable to a parameter alone.
Total-order index ST: includes all interactions involving the parameter.
ST - S1 quantifies interaction effects.
"""

from dataclasses import replace

import numpy as np

from sim.analytical import compute
from sim.spec import ScenarioSpec


PROBLEM = {
    "num_vars": 6,
    "names": ["Distance", "Bandwidth", "Buffer", "Utilization", "Loss", "Flows"],
    "bounds": [
        [50.0, 8000.0],     # Distance km
        [0.1, 100.0],       # Bandwidth Gbps
        [10_000, 5_000_000],  # Buffer bytes
        [0.10, 0.95],       # Utilization
        [0.00, 0.05],       # Loss
        [1, 32],            # Flows
    ],
}


def _spec_from_row(baseline: ScenarioSpec, row) -> ScenarioSpec:
    spec = replace(baseline,
                   topology=replace(baseline.topology,
                                    distance_km=float(row[0]),
                                    link_bandwidth_gbps=float(row[1])))
    spec = replace(spec, congestion=replace(spec.congestion,
                                            buffer_bytes=int(row[2])))
    spec = replace(spec, traffic=replace(spec.traffic,
                                         utilization=float(row[3]),
                                         loss_rate=float(row[4]),
                                         n_flows=int(row[5])))
    return spec


def sobol_analysis(baseline: ScenarioSpec, n_samples: int = 256) -> dict:
    """Run a Sobol analysis on the analytical engine.

    n_samples * (num_vars + 2) total runs for first-order only. With 6 vars and
    n_samples=256, that's ~2048 evaluations - sub-second on the analytical engine.
    """
    from SALib.analyze import sobol as sobol_analyze
    from SALib.sample import sobol as sobol_sample

    samples = sobol_sample.sample(PROBLEM, n_samples, calc_second_order=False)
    Y = np.empty(samples.shape[0])
    for i, row in enumerate(samples):
        Y[i] = compute(_spec_from_row(baseline, row)).total_ms
    # Replace any inf/nan with the largest finite value to avoid SALib warnings
    if not np.all(np.isfinite(Y)):
        finite_max = np.nanmax(Y[np.isfinite(Y)]) if np.any(np.isfinite(Y)) else 1.0
        Y = np.where(np.isfinite(Y), Y, finite_max)
    Si = sobol_analyze.analyze(PROBLEM, Y, calc_second_order=False,
                               print_to_console=False)
    return {
        "names": PROBLEM["names"],
        "S1": Si["S1"].tolist(),
        "ST": Si["ST"].tolist(),
        "S1_conf": Si["S1_conf"].tolist(),
        "ST_conf": Si["ST_conf"].tolist(),
        "n_evaluations": int(samples.shape[0]),
        "Y_mean": float(np.mean(Y)),
        "Y_std": float(np.std(Y)),
    }
