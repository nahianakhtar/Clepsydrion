"""Riemann-Siegel evaluation of Hardy's Z-function in float64.

Z(t) = 2 sum_{n<=N} n^{-1/2} cos(theta(t) - t log n)
       + (-1)^{N-1} a^{-1/2} [C0(p) + C1(p)/a + C2(p)/a^2] + O(a^{-7/2}),
with a = sqrt(t / 2 pi), N = floor(a), p = a - N.

The coefficient functions follow Edwards, "Riemann's Zeta Function", ch. 7:
C0 = Psi(p) = cos(2 pi (p^2 - p - 1/16)) / cos(2 pi p),
C1 = -Psi'''(p) / (96 pi^2),
C2 = Psi''(p) / (64 pi^2) + Psi''''(p) / (18432 pi^4).
The derivatives are tabulated once with mpmath at 40 digits and interpolated
with a clamped cubic spline.
"""

from __future__ import annotations

import functools
import math

import mpmath
import numpy as np
import numpy.typing as npt
from scipy.interpolate import CubicSpline

FloatArray = npt.NDArray[np.float64]
TWO_PI = 2.0 * math.pi


def theta(t: FloatArray | float) -> FloatArray:
    """Riemann-Siegel theta by its Stirling expansion (absolute error below 1e-12 for t >= 10)."""
    tt = np.asarray(t, dtype=np.float64)
    return (
        0.5 * tt * np.log(tt / TWO_PI)
        - 0.5 * tt
        - math.pi / 8.0
        + 1.0 / (48.0 * tt)
        + 7.0 / (5760.0 * tt**3)
        + 31.0 / (80640.0 * tt**5)
    )


def _psi(p: mpmath.mpf) -> mpmath.mpf:
    return mpmath.cos(2 * mpmath.pi * (p * p - p - mpmath.mpf(1) / 16)) / mpmath.cos(2 * mpmath.pi * p)


@functools.lru_cache(maxsize=1)
def _coefficient_splines(points: int = 1201) -> tuple[CubicSpline, CubicSpline, CubicSpline]:
    """Tabulate C0, C1, C2 on [0, 1]; removable singularities at p = 1/4, 3/4 are stepped around."""
    with mpmath.workdps(40):
        grid = np.linspace(0.0, 1.0, points)
        c0 = np.empty(points)
        c1 = np.empty(points)
        c2 = np.empty(points)
        pi = mpmath.pi
        for i, x in enumerate(grid):
            p = mpmath.mpf(x)
            if abs(x - 0.25) < 1e-12 or abs(x - 0.75) < 1e-12:
                p += mpmath.mpf("1e-25")
            d = [mpmath.diff(_psi, p, k) for k in range(5)]
            c0[i] = float(d[0])
            c1[i] = float(-d[3] / (96 * pi**2))
            c2[i] = float(d[2] / (64 * pi**2) + d[4] / (18432 * pi**4))
    return CubicSpline(grid, c0), CubicSpline(grid, c1), CubicSpline(grid, c2)


def hardy_z(t: FloatArray | float, block: int = 200_000) -> FloatArray:
    """Vectorised Hardy Z(t) for t >= 10 (absolute error of order a^{-7/2})."""
    tt = np.atleast_1d(np.asarray(t, dtype=np.float64))
    if np.any(tt < 10.0):
        raise ValueError("hardy_z requires t >= 10")
    s0, s1, s2 = _coefficient_splines()
    out = np.empty_like(tt)
    for lo in range(0, tt.size, block):
        seg = tt[lo : lo + block]
        a = np.sqrt(seg / TWO_PI)
        n_max = np.floor(a).astype(np.int64)
        p = a - n_max
        th = theta(seg)
        top = int(n_max.max())
        main = np.zeros_like(seg)
        for n in range(1, top + 1):
            mask = n_max >= n
            main += np.where(mask, np.cos(th - seg * math.log(n)) / math.sqrt(n), 0.0)
        sign = np.where(n_max % 2 == 1, 1.0, -1.0)
        rem = sign * a**-0.5 * (s0(p) + s1(p) / a + s2(p) / a**2)
        out[lo : lo + block] = 2.0 * main + rem
    return out
