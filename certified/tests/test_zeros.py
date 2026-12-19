from __future__ import annotations

import math

import mpmath
import numpy as np
import numpy.typing as npt

from clepsydrion_certified.zeros import ZeroSet, normalized_gaps, polish

# [VERBATIM_SOURCE: Odlyzko zeros1 table / mpmath.zetazero(1), 20 digits]
GAMMA_1 = 14.134725141734693790


def test_count_certified(zeros_8000: ZeroSet) -> None:
    assert zeros_8000.complete
    assert zeros_8000.certified_count == int(mpmath.nzeros(8000))


def test_zero_one_after_polish(gammas_8000: npt.NDArray[np.float64]) -> None:
    zs = ZeroSet(gammas_8000[:3], 30.0, 3)
    assert abs(polish(zs, workers=1).gammas[0] - GAMMA_1) < 1e-12


def test_lehmer_pair_ordinates(gammas_8000: npt.NDArray[np.float64]) -> None:
    # Lehmer (1956): zeros 6709 and 6710 near t = 7005.06, 7005.10
    a = float(mpmath.zetazero(6709).imag)
    b = float(mpmath.zetazero(6710).imag)
    assert abs(gammas_8000[6708] - a) < 1e-5
    assert abs(gammas_8000[6709] - b) < 1e-5


def test_sorted_and_distinct(gammas_8000: npt.NDArray[np.float64]) -> None:
    assert np.all(np.diff(gammas_8000) > 0)


def test_mean_normalized_gap_near_one(gammas_8000: npt.NDArray[np.float64]) -> None:
    d = normalized_gaps(gammas_8000)
    assert abs(float(d.mean()) - 1.0) < 0.02


def test_count_vs_smooth_term(gammas_8000: npt.NDArray[np.float64]) -> None:
    t = 8000.0
    smooth = float(mpmath.siegeltheta(t) / mpmath.pi + 1)
    # S(T) = N(T) - smooth is small: |S(T)| < 1 + 0.12 log T empirically for T < 1e4
    assert abs(gammas_8000.size - smooth) < 1 + 0.12 * math.log(t)


def test_low_zeros_polished_match_mpmath(gammas_8000: npt.NDArray[np.float64]) -> None:
    # float64 Riemann-Siegel error is largest at small t (up to ~1e-3); every zero must still be refined
    zs = ZeroSet(gammas_8000[:15], 70.0, 15)
    out = polish(zs, workers=2).gammas
    ref = np.array([float(mpmath.zetazero(n).imag) for n in range(1, 16)])
    assert float(np.max(np.abs(out - ref))) < 1e-12
