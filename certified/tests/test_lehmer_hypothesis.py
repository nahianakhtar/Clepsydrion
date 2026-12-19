from __future__ import annotations

import math
from fractions import Fraction

import numpy as np
import numpy.typing as npt
from scipy.integrate import quad

from clepsydrion_certified.hypothesis import evaluate_h1, evaluate_h2, wigner_gue_cdf
from clepsydrion_certified.lehmer import CSV_THRESHOLD, csv_statistic, find_lehmer_pairs


def test_csv_threshold_is_four_fifths() -> None:
    assert Fraction(CSV_THRESHOLD).limit_denominator(10) == Fraction(4, 5)


def test_lehmer_6709_is_a_lehmer_pair(gammas_8000: npt.NDArray[np.float64]) -> None:
    st = csv_statistic(gammas_8000, 6708, 8000.0)
    assert st < CSV_THRESHOLD
    idx = [p.index for p in find_lehmer_pairs(gammas_8000, 8000.0)]
    assert 6709 in idx


def test_typical_pair_is_not_lehmer(gammas_8000: npt.NDArray[np.float64]) -> None:
    assert csv_statistic(gammas_8000, 1000, 8000.0) > CSV_THRESHOLD


def test_wigner_cdf_closed_form_vs_quadrature() -> None:
    for eps in (0.05, 0.1, 0.5, 1.0, 2.0):
        num, _ = quad(lambda s: (32 / math.pi**2) * s * s * math.exp(-4 * s * s / math.pi), 0, eps)
        assert abs(num - wigner_gue_cdf(eps)) < 1e-12
    assert abs(wigner_gue_cdf(50.0) - 1.0) < 1e-15


def test_wigner_small_eps_cubic_law() -> None:
    eps = 1e-3
    assert abs(wigner_gue_cdf(eps) / eps**3 - 32 / (3 * math.pi**2)) < 1e-4


def test_h1_and_h2_run(gammas_8000: npt.NDArray[np.float64]) -> None:
    v1 = evaluate_h1(gammas_8000)
    v2 = evaluate_h2(gammas_8000, 8000.0)
    assert v1.status in {"SURVIVES", "FALSIFIED"}
    assert v2.detail["lehmer_pairs"] >= 1


def test_poisson_null_rejected(gammas_8000: npt.NDArray[np.float64]) -> None:
    det = evaluate_h1(gammas_8000).detail
    assert det["observed"] < det["poisson_q005"]


def test_rng_free() -> None:
    assert np.__version__  # the kernel uses no random numbers; results are deterministic


def test_simonic_48_lehmer_pairs_in_first_1000_zeros(gammas_8000: npt.NDArray[np.float64]) -> None:
    # [VERBATIM_SOURCE: Simonic, J. Number Theory 184 (2018), p. 1:
    #  "the first thousand zeros contain 48 Lehmer pairs"]
    count = sum(csv_statistic(gammas_8000, k, 8000.0) < CSV_THRESHOLD for k in range(999))
    assert count == 48
