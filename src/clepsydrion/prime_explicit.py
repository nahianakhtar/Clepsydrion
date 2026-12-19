"""
Exact Chebyshev Prime Staircase psi(x), Weil-Guinand Explicit Formula Synthesizer,
Schoenfeld (1976) Explicit RH Error Envelope, and Guth-Maynard (2024) Zero-Density Bounds.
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
class ExplicitSynthesisSummary:
    x_max: float
    num_zeros_k: int
    l2_truncation_rmse: float
    max_abs_chebyshev_error: float
    max_schoenfeld_ratio: float
    schoenfeld_bound_satisfied: bool
    samples_x: tuple[float, ...]
    exact_psi: tuple[float, ...]
    explicit_psi_k: tuple[float, ...]
    schoenfeld_envelope: tuple[float, ...]


def von_mangoldt_table(n_max: int) -> list[float]:
    """Compute exact von Mangoldt weights Lambda(n) for 0 <= n <= n_max via prime-power sieve."""
    limit = require_positive_int(n_max, "n_max", minimum=2)
    is_prime = bytearray(b"\x01") * (limit + 1)
    is_prime[0] = 0
    is_prime[1] = 0
    for p in range(2, int(math.isqrt(limit)) + 1):
        if is_prime[p]:
            is_prime[p * p : limit + 1 : p] = b"\x00" * (((limit - p * p) // p) + 1)

    lam = [0.0] * (limit + 1)
    for p in range(2, limit + 1):
        if is_prime[p]:
            lp = math.log(float(p))
            pk = p
            while pk <= limit:
                lam[pk] = lp
                pk *= p
    return lam


def chebyshev_psi_prefix(n_max: int) -> list[float]:
    """Return cumulative Chebyshev sum psi(n) = sum_{m <= n} Lambda(m) for 0 <= n <= n_max."""
    lam = von_mangoldt_table(n_max)
    acc = 0.0
    out = [0.0] * len(lam)
    for i, val in enumerate(lam):
        acc += val
        out[i] = acc
    return out


def exact_chebyshev_psi(x: float, prefix_table: Sequence[float] | None = None) -> float:
    """Exact Chebyshev prime-power staircase psi(x) = sum_{p^k <= x} log(p), half-jump at integers."""
    xx = require_finite_float(x, "x")
    if xx < 2.0:
        return 0.0
    n_floor = int(math.floor(xx))
    tbl = prefix_table if prefix_table is not None and len(prefix_table) > n_floor else chebyshev_psi_prefix(n_floor)
    # Riemann-von Mangoldt normalized psi_0(x) takes half the jump at exact prime powers
    if abs(xx - float(n_floor)) < 1e-12 and n_floor >= 2:
        jump = tbl[n_floor] - tbl[n_floor - 1]
        return tbl[n_floor] - 0.5 * jump
    return tbl[n_floor]


def schoenfeld_rh_bound(x: float) -> float:
    """
    Schoenfeld (1976, Math. Comp. 30, Corollary 1 to Theorem 10):
    Under the Riemann Hypothesis, |psi(x) - x| < (1 / (8 * pi)) * sqrt(x) * (log x)^2 for all x >= 73.2.
    """
    xx = require_finite_float(x, "x")
    if xx <= 1.0:
        return 0.0
    lx = math.log(xx)
    return (1.0 / (8.0 * math.pi)) * math.sqrt(xx) * (lx * lx)


def explicit_psi_truncated(x: float, gammas: Sequence[float], k_terms: int | None = None) -> float:
    """
    Truncated Riemann-von Mangoldt / Weil-Guinand explicit formula for x > 1:
      psi_K(x) = x - 2*sqrt(x) * sum_{k=1}^K [0.5*cos(g_k*log x) + g_k*sin(g_k*log x)] / (0.25 + g_k^2)
                 - log(2*pi) - 0.5*log(1 - x^{-2})
    [VERBATIM_SOURCE: Riemann 1859; Davenport, Multiplicative Number Theory, Ch. 17].
    """
    xx = require_finite_float(x, "x")
    if xx <= 1.05:
        raise ValueError("Explicit formula requires x > 1.05")
    k_lim = len(gammas) if k_terms is None else require_positive_int(k_terms, "k_terms", minimum=1)
    k_use = min(k_lim, len(gammas))

    lx = math.log(xx)
    osc = 0.0
    for j in range(k_use):
        g = float(gammas[j])
        phase = g * lx
        osc += (0.5 * math.cos(phase) + g * math.sin(phase)) / (0.25 + g * g)

    trivial_zeros_term = -0.5 * math.log(1.0 - 1.0 / (xx * xx))
    return xx - 2.0 * math.sqrt(xx) * osc - math.log(2.0 * math.pi) + trivial_zeros_term


def synthesize_prime_staircase(
    gammas: Sequence[float],
    x_min: float = 2.0,
    x_max: float = 120.0,
    k_terms: int = 80,
    num_samples: int = 240,
) -> ExplicitSynthesisSummary:
    """Evaluate exact psi(x) vs truncated explicit formula psi_K(x) and Schoenfeld's RH envelope."""
    xa = require_finite_float(x_min, "x_min")
    xb = require_finite_float(x_max, "x_max")
    k_use = min(require_positive_int(k_terms, "k_terms", minimum=1), len(gammas))
    n_pts = require_positive_int(num_samples, "num_samples", minimum=10)
    if xa < 1.5 or xb <= xa:
        raise ValueError("Require 1.5 <= x_min < x_max")

    prefix = chebyshev_psi_prefix(int(math.ceil(xb)) + 2)
    dx = (xb - xa) / float(n_pts - 1)
    xs: list[float] = []
    exact_vals: list[float] = []
    approx_vals: list[float] = []
    env_vals: list[float] = []

    sq_err = 0.0
    cnt_l2 = 0
    max_cheb = 0.0
    max_ratio = 0.0
    sch_ok = True

    for i in range(n_pts):
        xv = xa + i * dx
        # Avoid exact integers by +1e-4 offset for smooth L2 interior comparison
        xv_eval = xv + 1e-4 if abs(xv - round(xv)) < 1e-6 else xv
        ex = exact_chebyshev_psi(xv_eval, prefix_table=prefix)
        ap = explicit_psi_truncated(xv_eval, gammas, k_terms=k_use)
        sch = schoenfeld_rh_bound(xv_eval)

        xs.append(round(xv_eval, 4))
        exact_vals.append(round(ex, 5))
        approx_vals.append(round(ap, 5))
        env_vals.append(round(sch, 5))

        diff_k = ex - ap
        sq_err += diff_k * diff_k
        cnt_l2 += 1

        cheb_err = abs(ex - xv_eval)
        if cheb_err > max_cheb:
            max_cheb = cheb_err
        if xv_eval >= 73.2 and sch > 0.0:
            ratio = cheb_err / sch
            if ratio > max_ratio:
                max_ratio = ratio
            if cheb_err >= sch:
                sch_ok = False

    rmse = math.sqrt(sq_err / float(max(cnt_l2, 1)))
    return ExplicitSynthesisSummary(
        x_max=xb,
        num_zeros_k=k_use,
        l2_truncation_rmse=rmse,
        max_abs_chebyshev_error=max_cheb,
        max_schoenfeld_ratio=max_ratio,
        schoenfeld_bound_satisfied=sch_ok,
        samples_x=tuple(xs),
        exact_psi=tuple(exact_vals),
        explicit_psi_k=tuple(approx_vals),
        schoenfeld_envelope=tuple(env_vals),
    )


def zero_density_exponents(sigma: float) -> dict[str, float]:
    """
    Compare zero-density exponents A(sigma)*(1 - sigma) in N(sigma, T) << T^{A(sigma)(1-sigma) + o(1)}
    for sigma in [0.5, 1.0]:
      - Ingham (1940): 3*(1 - sigma) / (2 - sigma)  [sharp for 1/2 <= sigma <= 3/4]
      - Huxley (1972): (12/5)*(1 - sigma) = 2.400000*(1 - sigma)  [sharp previously for sigma > 3/4]
      - Classical best pre-2024: min(Ingham, Huxley)  [peak 3/5 = 0.600 at sigma = 3/4]
      - Guth-Maynard (2024, arXiv:2405.20552, [PREPRINT_RADAR_ONLY]): (30/13)*(1 - sigma)
        with new intersection at sigma = 7/10 (peak exponent 9/13 = 0.6923 vs 3/4 peak reduced to 15/26 = 0.5769).
    """
    sig = require_finite_float(sigma, "sigma")
    if sig < 0.5 or sig > 1.0:
        raise ValueError("sigma must lie in [0.5, 1.0]")
    one_m = 1.0 - sig
    ingham = (3.0 * one_m) / (2.0 - sig)
    huxley = (12.0 / 5.0) * one_m
    guth_maynard_linear = (30.0 / 13.0) * one_m
    pre_2024_envelope = min(ingham, huxley)
    post_2024_envelope = min(ingham, guth_maynard_linear)
    return {
        "sigma": round(sig, 4),
        "ingham_1940": round(ingham, 6),
        "huxley_1972": round(huxley, 6),
        "guth_maynard_2024": round(guth_maynard_linear, 6),
        "pre_2024_best": round(pre_2024_envelope, 6),
        "post_2024_best": round(post_2024_envelope, 6),
        "prime_gap_theta_huxley": round(7.0 / 12.0, 6),
        "prime_gap_theta_guth_maynard": round(17.0 / 30.0, 6),
    }


def zero_density_curve(num_points: int = 51) -> list[dict[str, float]]:
    """Sample zero-density exponent curves across sigma in [0.50, 1.00]."""
    pts = require_positive_int(num_points, "num_points", minimum=5)
    return [zero_density_exponents(0.5 + 0.5 * i / float(pts - 1)) for i in range(pts)]
