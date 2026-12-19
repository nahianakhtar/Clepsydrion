"""Pre-registered falsifiable hypotheses of the Clepsydrion programme.

All constants below were fixed in source before the first full run on the
12,519 certified zeros with gamma <= 12000. A verdict of FALSIFIED is a
legitimate outcome and is reported, not tuned away.

H1  Small-gap law. The count K of normalized gaps delta_n < EPS_H1 lies inside
    the central 99% Poisson interval around the GUE Wigner-surmise expectation
    M F_W(EPS_H1), and below the 0.5% quantile of the Poisson-spacing
    expectation M (1 - exp(-EPS_H1)).
H2  Lehmer containment. Every CSV Lehmer pair (statistic < 4/5) has normalized
    gap delta < DELTA_H2.
H3  Explicit-formula envelope transfer. With C fitted as the maximum of
    |psi(x) - psi_T(x)| / B(x) over calibration points x in [10.5, 1000.5],
    B(x) = x log^2(xT)/T + log x, the inequality |psi - psi_T| <= C B(x) holds at
    every held-out point x in [1000.5, 10000.5] (half-integers, so x is never a
    prime power).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
from scipy.special import erf
from scipy.stats import poisson

from clepsydrion_certified.explicit import psi_explicit, truncation_envelope
from clepsydrion_certified.lehmer import find_lehmer_pairs
from clepsydrion_certified.primes import psi_table
from clepsydrion_certified.zeros import normalized_gaps

FloatArray = npt.NDArray[np.float64]

EPS_H1 = 0.10  # [PROJECT_TUNED: H1 small-gap threshold, fixed pre-run]
ALPHA = 0.01  # [PROJECT_TUNED: two-sided Poisson level]
DELTA_H2 = 0.25  # [PROJECT_TUNED: H2 containment bound, fixed pre-run]
CAL_RANGE = (10.5, 1000.5)
TEST_RANGE = (1000.5, 10000.5)


def gue_exact_cdf_series(eps: float) -> float:
    """Exact GUE nearest-neighbour spacing CDF from the small-s series of the sine-kernel density,
    p(s) = pi^2 s^2/3 - 2 pi^4 s^4/45 + pi^6 s^6/315 + O(s^8) (Mehta; Odlyzko 1987, eq. (2.23)).
    At eps = 0.1 the truncation error is below 1e-9; reported for comparison only, H1 is unchanged.
    """
    p = math.pi
    return p**2 * eps**3 / 9 - 2 * p**4 * eps**5 / 225 + p**6 * eps**7 / 2205


def wigner_gue_cdf(eps: float) -> float:
    """GUE Wigner surmise CDF.

    P(s < eps) for p(s) = (32/pi^2) s^2 exp(-4 s^2/pi), in closed form
    erf(2 eps/sqrt(pi)) - (4 eps/pi) exp(-4 eps^2/pi).
    """
    return float(erf(2 * eps / math.sqrt(math.pi)) - (4 * eps / math.pi) * math.exp(-4 * eps * eps / math.pi))


@dataclass(frozen=True)
class Verdict:
    name: str
    status: str
    detail: dict[str, Any]


def evaluate_h1(gammas: FloatArray) -> Verdict:
    d = normalized_gaps(gammas)
    m = int(d.size)
    k = int(np.sum(d < EPS_H1))
    mu_g = m * wigner_gue_cdf(EPS_H1)
    mu_p = m * (1 - math.exp(-EPS_H1))
    lo, hi = poisson.ppf(ALPHA / 2, mu_g), poisson.ppf(1 - ALPHA / 2, mu_g)
    p_lo = poisson.ppf(ALPHA / 2, mu_p)
    ok = bool(lo <= k <= hi and k < p_lo)
    return Verdict(
        "H1",
        "SURVIVES" if ok else "FALSIFIED",
        {
            "gaps": m,
            "eps": EPS_H1,
            "observed": k,
            "wigner_surmise_expected": round(mu_g, 3),
            "gue_exact_expected": round(m * gue_exact_cdf_series(EPS_H1), 3),
            "gue_interval_99": [int(lo), int(hi)],
            "poisson_expected": round(mu_p, 1),
            "poisson_q005": int(p_lo),
            "mean_normalized_gap": round(float(d.mean()), 6),
        },
    )


def evaluate_h2(gammas: FloatArray, t_max: float) -> Verdict:
    pairs = find_lehmer_pairs(gammas, t_max)
    d = normalized_gaps(gammas)
    worst = max((float(d[p.index - 1]) for p in pairs), default=0.0)
    ok = all(d[p.index - 1] < DELTA_H2 for p in pairs)
    return Verdict(
        "H2",
        "SURVIVES" if ok else "FALSIFIED",
        {
            "lehmer_pairs": len(pairs),
            "max_normalized_gap_among_pairs": round(worst, 6),
            "bound": DELTA_H2,
            "pairs": [{**asdict(p), "normalized_gap": round(float(d[p.index - 1]), 6)} for p in pairs],
        },
    )


def evaluate_h3(gammas: FloatArray) -> Verdict:
    t_cut = float(gammas[-1])
    xs_c = np.arange(CAL_RANGE[0], CAL_RANGE[1] + 0.5, 1.0)
    xs_t = np.arange(TEST_RANGE[0], TEST_RANGE[1] + 0.5, 1.0)
    table = psi_table(int(TEST_RANGE[1]) + 1)
    err_c = np.abs(table[np.floor(xs_c).astype(int)] - psi_explicit(xs_c, gammas))
    err_t = np.abs(table[np.floor(xs_t).astype(int)] - psi_explicit(xs_t, gammas))
    c_fit = float(np.max(err_c / truncation_envelope(xs_c, t_cut)))
    ratio_t = err_t / truncation_envelope(xs_t, t_cut)
    worst = float(np.max(ratio_t))
    ok = bool(worst <= c_fit)
    return Verdict(
        "H3",
        "SURVIVES" if ok else "FALSIFIED",
        {
            "T": round(t_cut, 6),
            "C_fit": round(c_fit, 6),
            "max_test_ratio": round(worst, 6),
            "max_abs_err_cal": round(float(err_c.max()), 6),
            "max_abs_err_test": round(float(err_t.max()), 6),
            "rms_err_test": round(float(np.sqrt(np.mean(err_t**2))), 6),
            "test_points": int(xs_t.size),
        },
    )
