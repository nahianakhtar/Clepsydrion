"""Csordas-Smith-Varga Lehmer-pair statistic.

For consecutive ordinates gamma_k < gamma_{k+1} with gap D, CSV define
    g(k) = sum_{n not in {k, k+1}} [ (gamma_n - gamma_k)^{-2} + (gamma_n - gamma_{k+1})^{-2} ],
the sum running over all real zeros of Xi, that is over +gamma_n and -gamma_n.
The pair is a Lehmer pair when D^2 g(k) < 4/5. Zeros above the enumeration
height T are replaced by the approximation log(T/2pi) / (2 pi (T - u)) to the density
integral int_T^inf log(t/2pi)/(2pi) (t-u)^{-2} dt. This is an approximation, not a bound: the
density grows with t, so the integral exceeds it slightly, and the rigorous tail lemma of
Csordas, Odlyzko, Smith and Varga (1993) applies only from about 3e8. The pair count is therefore
a numerical classification; it is 667, 667 and 666 when the tail term is dropped, kept or doubled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]
CSV_THRESHOLD = 0.8


@dataclass(frozen=True)
class LehmerPair:
    index: int  # 1-based index k of the lower zero
    gamma_k: float
    gamma_k1: float
    gap: float
    statistic: float


def csv_statistic(gammas: FloatArray, k0: int, t_max: float) -> float:
    """D^2 g(k) for the pair (k0, k0+1), 0-based k0."""
    g = np.asarray(gammas, dtype=np.float64)
    u, v = g[k0], g[k0 + 1]
    others = np.delete(g, [k0, k0 + 1])
    s = (
        np.sum((others - u) ** -2.0)
        + np.sum((others - v) ** -2.0)
        + np.sum((g + u) ** -2.0)
        + np.sum((g + v) ** -2.0)
    )
    dens = math.log(t_max / (2 * math.pi)) / (2 * math.pi)
    s += dens / (t_max - u) + dens / (t_max - v)
    return float((v - u) ** 2 * s)


def find_lehmer_pairs(
    gammas: FloatArray, t_max: float, screen_gap: float = math.inf, guard: float = 200.0
) -> list[LehmerPair]:
    """Evaluate the full CSV statistic for every consecutive pair (optional normalized-gap screen).

    The default applies no screen: an earlier 0.5 screen silently dropped a pair with delta = 0.502.

    Pairs closer than `guard` to t_max are skipped because the tail estimate dominates there.
    """
    g = np.asarray(gammas, dtype=np.float64)
    delta = np.diff(g) * np.log(g[:-1] / (2 * math.pi)) / (2 * math.pi)
    out: list[LehmerPair] = []
    for k0 in np.nonzero(delta < screen_gap)[0]:
        if g[k0 + 1] > t_max - guard:
            continue
        st = csv_statistic(g, int(k0), t_max)
        if st < CSV_THRESHOLD:
            out.append(LehmerPair(int(k0) + 1, float(g[k0]), float(g[k0 + 1]), float(g[k0 + 1] - g[k0]), st))
    return out
