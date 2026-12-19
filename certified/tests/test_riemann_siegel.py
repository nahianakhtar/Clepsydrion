from __future__ import annotations

import mpmath
import numpy as np
import pytest

from clepsydrion_certified.riemann_siegel import _coefficient_splines, hardy_z, theta


@pytest.mark.parametrize("t", [10.0, 14.134725, 100.0, 1000.0, 7005.08, 11999.3])
def test_theta_matches_mpmath(t: float) -> None:
    assert abs(float(theta(t)) - float(mpmath.siegeltheta(t))) < 1e-9


@pytest.mark.parametrize("t", [200.0, 1000.1, 5000.5, 7005.08, 10000.0, 11999.3])
def test_hardy_z_within_gabcke_bound(t: float) -> None:
    # Gabcke (1979): for t >= 200 the remainder after C0, C1, C2 is below B2 t^(-7/4), B2 = 0.011
    # [VERBATIM_SOURCE: Borwein, Bradley, Crandall, J. Comput. Appl. Math. 121 (2000), p. 260]
    assert abs(float(hardy_z(t)[0]) - float(mpmath.siegelz(t))) < 0.011 * t**-1.75


def test_c2_uses_sixth_derivative() -> None:
    # Siegel 1932 eq. (45): C2 = Psi''/(64 pi^2) + Psi^(6)/(18432 pi^4); value at p = 0.3 by direct mpmath
    with mpmath.workdps(40):
        two_pi = 2 * mpmath.pi
        psi = lambda q: mpmath.cos(two_pi * (q * q - q - mpmath.mpf(1) / 16)) / mpmath.cos(two_pi * q)  # noqa: E731
        p = mpmath.mpf("0.3")
        want = mpmath.diff(psi, p, 2) / (64 * mpmath.pi**2) + mpmath.diff(psi, p, 6) / (18432 * mpmath.pi**4)
    assert abs(float(_coefficient_splines()[2](0.3)) - float(want)) < 1e-9


def test_hardy_z_rejects_small_t() -> None:
    with pytest.raises(ValueError):
        hardy_z(np.array([5.0]))


def test_first_zero_sign_change() -> None:
    z = hardy_z(np.array([14.13, 14.14]))
    assert z[0] * z[1] < 0
