from __future__ import annotations

import math

import mpmath
import numpy as np
import pytest

from clepsydrion_certified.riemann_siegel import hardy_z, theta


@pytest.mark.parametrize("t", [10.0, 14.134725, 100.0, 1000.0, 7005.08, 11999.3])
def test_theta_matches_mpmath(t: float) -> None:
    assert abs(float(theta(t)) - float(mpmath.siegeltheta(t))) < 1e-9


@pytest.mark.parametrize("t", [200.0, 1000.1, 5000.5, 7005.08, 11999.3])
def test_hardy_z_matches_mpmath(t: float) -> None:
    # error budget a^{-7/2}, a = sqrt(t/2pi) [UNSTATED_ASSUMPTION: next RS term bounded by 1]
    a = math.sqrt(t / (2 * math.pi))
    assert abs(float(hardy_z(t)[0]) - float(mpmath.siegelz(t))) < 5 * a**-3.5


def test_hardy_z_rejects_small_t() -> None:
    with pytest.raises(ValueError):
        hardy_z(np.array([5.0]))


def test_first_zero_sign_change() -> None:
    z = hardy_z(np.array([14.13, 14.14]))
    assert z[0] * z[1] < 0
