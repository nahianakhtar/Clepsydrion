"""Truncated von Mangoldt explicit formula.

psi_0(x) = x - sum_{|gamma| <= T} x^rho / rho - log(2 pi) - (1/2) log(1 - x^{-2}),
with the zero sum taken in conjugate pairs: 2 Re(x^{1/2 + i gamma} / (1/2 + i gamma)).
This assumes every zero in range lies on the critical line, which the certified
enumeration in clepsydrion.zeros establishes for gamma <= T.
"""

from __future__ import annotations

import math

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]


def psi_explicit(x: FloatArray, gammas: FloatArray, block: int = 2048) -> FloatArray:
    xs = np.asarray(x, dtype=np.float64)
    lx = np.log(xs)
    total = np.zeros_like(xs)
    g = np.asarray(gammas, dtype=np.float64)
    for lo in range(0, g.size, block):
        gb = g[lo : lo + block]
        rho = 0.5 + 1j * gb
        phase = np.exp(np.outer(lx, rho))
        total += 2.0 * np.real(phase / rho).sum(axis=1)
    return xs - total - math.log(2 * math.pi) - 0.5 * np.log(1.0 - xs**-2.0)


def truncation_envelope(x: FloatArray, t_cut: float) -> FloatArray:
    """Shape of the classical truncation error O(x log^2(xT)/T + log x) (Davenport, ch. 17)."""
    xs = np.asarray(x, dtype=np.float64)
    env: FloatArray = xs * np.log(xs * t_cut) ** 2 / t_cut + np.log(xs)
    return env
