"""
Montgomery-Odlyzko GUE Random-Matrix Spectral Statistics, Unfolded Spacings,
Exact Wigner-Surmise vs Poisson Kolmogorov-Smirnov Tests, and Sine-Kernel Pair Correlation.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from clepsydrion.guards import (
    install_zero_network_audithook,
    require_finite_float,
    require_positive_int,
)

install_zero_network_audithook()


@dataclass(frozen=True)
class GueSpectralReport:
    num_zeros: int
    num_spacings: int
    mean_unfolded_spacing: float
    min_unfolded_spacing: float
    max_unfolded_spacing: float
    ks_statistic_gue: float
    ks_statistic_poisson: float
    gue_dominates_poisson: bool
    histogram_centers: tuple[float, ...]
    empirical_density: tuple[float, ...]
    wigner_gue_density: tuple[float, ...]
    poisson_density: tuple[float, ...]


def unfold_zero_height(gamma: float) -> float:
    """
    Riemann-von Mangoldt spectral unfolding map:
      tilde_gamma = (gamma / (2*pi)) * log(gamma / (2*pi*e)) + 7/8
    transforming asymptotic zero density to uniform unit mean spacing 1.0.
    """
    g = require_finite_float(gamma, "gamma")
    if g <= 0.0:
        raise ValueError("gamma must be > 0")
    two_pi = 2.0 * math.pi
    return (g / two_pi) * (math.log(g / two_pi) - 1.0) + 0.875


def normalized_spacings(gammas: Sequence[float]) -> list[float]:
    """Compute unfolded nearest-neighbor spacings s_n = tilde_gamma_{n+1} - tilde_gamma_n."""
    if len(gammas) < 3:
        raise ValueError("Require at least 3 ordered zero heights for spacing statistics")
    unfolded = [unfold_zero_height(float(g)) for g in gammas]
    raw = [unfolded[i + 1] - unfolded[i] for i in range(len(unfolded) - 1)]
    if any(s <= 0.0 for s in raw):
        raise ValueError("gammas must be strictly increasing")
    mean_s = sum(raw) / float(len(raw))
    return [s / mean_s for s in raw]


def gue_wigner_pdf(s: float) -> float:
    """GUE Wigner surmise PDF p_GUE(s) = (32 / pi^2) * s^2 * exp(-4 * s^2 / pi) for s >= 0."""
    ss = require_finite_float(s, "s")
    if ss <= 0.0:
        return 0.0
    return (32.0 / (math.pi * math.pi)) * (ss * ss) * math.exp(-4.0 * ss * ss / math.pi)


def gue_wigner_cdf(s: float) -> float:
    """
    Exact closed-form GUE Wigner surmise CDF:
      F_GUE(s) = erf(2 * s / sqrt(pi)) - (4 * s / pi) * exp(-4 * s^2 / pi)
    satisfying d/ds F_GUE(s) = p_GUE(s) identically.
    """
    ss = require_finite_float(s, "s")
    if ss <= 0.0:
        return 0.0
    return math.erf(2.0 * ss / math.sqrt(math.pi)) - (4.0 * ss / math.pi) * math.exp(-4.0 * ss * ss / math.pi)


def poisson_cdf(s: float) -> float:
    """Uncorrelated Poisson spacing CDF F_Poisson(s) = 1 - exp(-s) for s >= 0."""
    ss = require_finite_float(s, "s")
    if ss <= 0.0:
        return 0.0
    return 1.0 - math.exp(-ss)


def montgomery_pair_correlation_density(alpha: float) -> float:
    """
    Montgomery (1973) / Dyson GUE sine-kernel pair-correlation two-point function:
      R_2(alpha) = 1 - (sin(pi * alpha) / (pi * alpha))^2.
    """
    a = require_finite_float(alpha, "alpha")
    if abs(a) < 1e-12:
        return 0.0
    pa = math.pi * a
    sinc = math.sin(pa) / pa
    return 1.0 - sinc * sinc


def exact_ks_statistic(samples: Sequence[float], cdf_fn: object) -> float:
    """Exact one-sample two-sided Kolmogorov-Smirnov supremum D_n = sup_x |F_n(x) - F(x)|."""
    if not samples:
        raise ValueError("samples must be non-empty")
    if not callable(cdf_fn):
        raise TypeError("cdf_fn must be callable")
    ordered = sorted(float(x) for x in samples)
    n = len(ordered)
    d_max = 0.0
    for idx, val in enumerate(ordered, start=1):
        f_val = float(cdf_fn(val))
        d_plus = abs(float(idx) / float(n) - f_val)
        d_minus = abs(f_val - float(idx - 1) / float(n))
        d_max = max(d_max, d_plus, d_minus)
    return d_max


def analyze_gue_spacings(gammas: Sequence[float], num_bins: int = 16, s_max: float = 2.8) -> GueSpectralReport:
    """Compute unfolded zero-spacing histogram, GUE vs Poisson KS residuals, and repulsion diagnostics."""
    bins = require_positive_int(num_bins, "num_bins", minimum=6)
    s_hi = require_finite_float(s_max, "s_max")
    if s_hi <= 0.5:
        raise ValueError("s_max must be > 0.5")

    spacings = normalized_spacings(gammas)
    ks_gue = exact_ks_statistic(spacings, gue_wigner_cdf)
    ks_poi = exact_ks_statistic(spacings, poisson_cdf)

    bw = s_hi / float(bins)
    counts = [0] * bins
    for sv in spacings:
        b_idx = int(sv / bw)
        if 0 <= b_idx < bins:
            counts[b_idx] += 1

    n_sp = float(len(spacings))
    centers = [round((i + 0.5) * bw, 4) for i in range(bins)]
    emp_dens = [round(c / (n_sp * bw), 5) for c in counts]
    gue_dens = [round(gue_wigner_pdf(c), 5) for c in centers]
    poi_dens = [round(math.exp(-c), 5) for c in centers]

    return GueSpectralReport(
        num_zeros=len(gammas),
        num_spacings=len(spacings),
        mean_unfolded_spacing=round(sum(spacings) / n_sp, 6),
        min_unfolded_spacing=round(min(spacings), 6),
        max_unfolded_spacing=round(max(spacings), 6),
        ks_statistic_gue=round(ks_gue, 6),
        ks_statistic_poisson=round(ks_poi, 6),
        gue_dominates_poisson=(ks_gue < 0.50 * ks_poi),
        histogram_centers=tuple(centers),
        empirical_density=tuple(emp_dens),
        wigner_gue_density=tuple(gue_dens),
        poisson_density=tuple(poi_dens),
    )
