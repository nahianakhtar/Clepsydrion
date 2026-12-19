"""Differential check of the float64 Riemann-Siegel kernel against mpmath.siegelz.

Each sample error is reported as a fraction of Gabcke's bound 0.011 t^(-7/4) for the remainder after
C0, C1, C2 (valid for t >= 200; quoted in Borwein, Bradley, Crandall, J. Comput. Appl. Math. 121 (2000),
p. 260). A fraction above 1 flags a defect in the kernel, the coefficient tables, or theta.
"""

from __future__ import annotations

import mpmath
import numpy as np

from clepsydrion_certified.riemann_siegel import hardy_z

GABCKE_B2 = 0.011


def gabcke_ratios(t_min: float = 200.0, t_max: float = 12000.0, samples: int = 400, seed: int = 20261218) -> \
        dict[str, float]:
    rng = np.random.default_rng(seed)
    ts = np.sort(rng.uniform(t_min, t_max, samples))
    ours = hardy_z(ts)
    with mpmath.workdps(25):
        ref = np.array([float(mpmath.siegelz(t)) for t in ts])
    ratio = np.abs(ours - ref) / (GABCKE_B2 * ts**-1.75)
    k = int(np.argmax(ratio))
    return {"samples": float(samples), "max_ratio": float(ratio[k]), "t_at_max": float(ts[k]),
            "median_ratio": float(np.median(ratio))}
