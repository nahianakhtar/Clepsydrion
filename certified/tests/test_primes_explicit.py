from __future__ import annotations

import math
from decimal import Decimal

import numpy as np
import numpy.typing as npt

from clepsydrion_certified.explicit import psi_explicit
from clepsydrion_certified.primes import lcm_upto, prime_pi, psi_decimal, psi_table, sieve


def test_prime_pi_closed_vectors() -> None:
    # pi(10^k) for k = 1..6: 4, 25, 168, 1229, 9592, 78498
    assert [prime_pi(10**k) for k in range(1, 7)] == [4, 25, 168, 1229, 9592, 78498]


def test_lcm_exact_integer() -> None:
    assert lcm_upto(10) == 2520
    assert lcm_upto(20) == 232792560
    assert lcm_upto(30) == math.lcm(*range(1, 31))


def test_psi_decimal_vs_float_table() -> None:
    tab = psi_table(1000)
    for n in (10, 100, 997, 1000):
        assert abs(float(psi_decimal(n)) - tab[n]) < 1e-9


def test_psi_decimal_100_digits() -> None:
    v = psi_decimal(100, digits=30)
    assert isinstance(v, Decimal)
    # independent closed form: psi(100) = sum_{p <= 100} floor(log 100 / log p) log p
    ref = math.fsum(math.floor(math.log(100) / math.log(p)) * math.log(p) for p in sieve(100))
    assert abs(float(v) - ref) < 1e-12
    assert str(v).startswith("94.0453112293")


def test_sieve_small() -> None:
    assert sieve(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]


def test_explicit_formula_reproduces_psi(gammas_8000: npt.NDArray[np.float64]) -> None:
    xs = np.array([10.5, 100.5, 500.5, 1000.5])
    tab = psi_table(1001)
    approx = psi_explicit(xs, gammas_8000)
    exact = tab[np.floor(xs).astype(int)]
    assert np.max(np.abs(approx - exact)) < 0.5


def test_explicit_formula_improves_with_more_zeros(gammas_8000: npt.NDArray[np.float64]) -> None:
    xs = np.arange(100.5, 1000.5, 1.0)
    exact = psi_table(1001)[np.floor(xs).astype(int)]
    e_small = np.sqrt(np.mean((psi_explicit(xs, gammas_8000[:200]) - exact) ** 2))
    e_big = np.sqrt(np.mean((psi_explicit(xs, gammas_8000) - exact) ** 2))
    assert e_big < 0.25 * e_small
