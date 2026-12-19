"""Exact integer and Decimal ledgers for Chebyshev psi(x) and pi(x).

psi(x) = sum_{p^k <= x} log p = log lcm(1, ..., floor(x)); the lcm is held as an
exact Python integer, so the ledger has no rounding until the final logarithm.
"""

from __future__ import annotations

import math
from decimal import Decimal, getcontext

import numpy as np
import numpy.typing as npt


def sieve(n: int) -> list[int]:
    if n < 2:
        return []
    flags = bytearray([1]) * (n + 1)
    flags[0:2] = b"\x00\x00"
    for i in range(2, math.isqrt(n) + 1):
        if flags[i]:
            flags[i * i :: i] = bytearray(len(flags[i * i :: i]))
    return [i for i in range(n + 1) if flags[i]]


def prime_pi(x: float) -> int:
    return len(sieve(math.floor(x)))


def lcm_upto(n: int) -> int:
    out = 1
    for p in sieve(n):
        pk = p
        while pk * p <= n:
            pk *= p
        out *= pk
    return out


def psi_decimal(x: float, digits: int = 50) -> Decimal:
    """psi(x) to `digits` significant digits via Decimal ln of the exact lcm."""
    getcontext().prec = digits + 10
    return +Decimal(lcm_upto(math.floor(x))).ln()


def psi_table(n_max: int) -> npt.NDArray[np.float64]:
    """psi(n) for integers 0..n_max as float64 (cumulative von Mangoldt)."""
    lam = np.zeros(n_max + 1)
    for p in sieve(n_max):
        lp = math.log(p)
        pk = p
        while pk <= n_max:
            lam[pk] = lp
            pk *= p
    return np.cumsum(lam)
