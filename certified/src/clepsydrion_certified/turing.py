"""Turing's method: an upper bound for N(T0) from the zeros found just above T0.

With S(t) = N(t) - theta(t)/pi - 1 and Trudgian's bound (Math. Comp. 80 (2011), Thm 2.2)
    | int_{t1}^{t2} S(t) dt | <= 2.067 + 0.059 log t2   for t2 > t1 > 168 pi,
any set of zeros found in (T0, T0 + h] with counting function F gives
    N(T0) <= (1/h) [ a + b log(T0 + h) + int_{T0}^{T0+h} (theta(t)/pi + 1 - F(t)) dt ].
Missing a zero above T0 only enlarges the bound, so the estimate stays valid. Together with the
lower bound from sign changes of Z on (0, T0], N(T0) is proved once floor(bound) equals that count.
"""

from __future__ import annotations

import math

import mpmath
import numpy as np
import numpy.typing as npt
from scipy.optimize import brentq

from clepsydrion_certified.riemann_siegel import hardy_z

FloatArray = npt.NDArray[np.float64]
TRUDGIAN_2011 = (2.067, 0.059)


def turing_upper_bound(t0: float, h: float, zeros_above: FloatArray, a: float = TRUDGIAN_2011[0],
                       b: float = TRUDGIAN_2011[1]) -> float:
    if t0 <= 168 * math.pi or h <= 0:
        raise ValueError("Trudgian's bound needs t0 > 168 pi and h > 0")
    z = np.asarray(zeros_above, dtype=np.float64)
    z = z[(z > t0) & (z <= t0 + h)]
    int_f = float(np.sum(t0 + h - z))
    with mpmath.workdps(25):
        int_theta = float(mpmath.quad(mpmath.siegeltheta, [t0, t0 + h / 2, t0 + h]))
    return (a + b * math.log(t0 + h) + int_theta / math.pi + h - int_f) / h


def zeros_above(t0: float, h: float, step: float = 0.01) -> FloatArray:
    """Sign changes of Z on (t0, t0 + h], refined by Brent's method (a lower count is still safe)."""
    grid = np.arange(t0, t0 + h + step, step)
    z = hardy_z(grid)
    idx = np.nonzero(np.sign(z[:-1]) != np.sign(z[1:]))[0]
    f = lambda x: float(hardy_z(x)[0])  # noqa: E731
    return np.array([brentq(f, grid[i], grid[i + 1], xtol=1e-12) for i in idx], dtype=np.float64)
