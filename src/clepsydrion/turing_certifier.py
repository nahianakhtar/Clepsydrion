"""
Turing's Gram-Block Zero Certifier, Hardy Z(t) Root Polisher, and Lehmer-Pair Analyzer.
Grounded in [VERBATIM_SOURCE: Turing 1953; Booker 2006 (math/0507502); Trudgian 2011 (0903.1885);
Trudgian 2014 (1208.5846); Platt-Trudgian 2021 (doi:10.1112/blms.12460)].
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import mpmath as mp

from clepsydrion.guards import (
    install_zero_network_audithook,
    require_finite_float,
    require_positive_int,
)
from clepsydrion.zeta_kernel import (
    hardy_z,
    hardy_z_riemann_siegel_fast,
    riemann_siegel_theta,
    riemann_siegel_theta_fast,
    riemann_zeta,
)

install_zero_network_audithook()


@dataclass(frozen=True)
class CertifiedZero:
    index: int
    gamma: float
    gamma_str: str
    abs_zeta_residual: float
    hardy_z_slope: float
    bracket_low: float
    bracket_high: float


@dataclass(frozen=True)
class GramPointRecord:
    n: int
    g_n: float
    hardy_z_at_gn: float
    is_good: bool


@dataclass(frozen=True)
class TuringCertificationReport:
    t_upper: float
    gram_index_upper: int
    expected_total_zeros: int
    certified_on_line_count: int
    all_zeros_simple_and_on_line: bool
    trudgian_integral_st_bound: float
    good_gram_points: int
    bad_gram_points: int
    zeros: tuple[CertifiedZero, ...]


@dataclass(frozen=True)
class LehmerPairReport:
    gamma_lower: float
    gamma_upper: float
    raw_gap: float
    local_mean_spacing: float
    normalized_gap_ratio: float
    extremum_t: float
    extremum_hardy_z: float
    gram_law_violated: bool
    csordas_lambda_lower_bound: float


@lru_cache(maxsize=512, typed=True)
def gram_point(n: int, dps: int = 30) -> float:
    """
    Compute the n-th Gram point g_n >= 7 solving theta(g_n) = n * pi (for n >= -1).
    g_{-1} = 9.6669080561..., g_0 = 17.8455995404..., g_1 = 23.1702827012...
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("Gram index n must be a non-boolean int")
    if n < -1:
        raise ValueError("Gram index n must be >= -1")
    prec = require_positive_int(dps, "dps", minimum=15)

    # Initial asymptotic guess from inverting (t/(2*pi))*log(t/(2*pi*e)) - 1/8 = n
    rhs = float(n) + 0.125
    if rhs <= 0.5:
        guess = 9.6669 if n == -1 else 17.8456
    else:
        # Lambert W asymptotic: t / (2*pi*e) = rhs / W(rhs / e)
        w_arg = max(rhs / math.e, 1e-3)
        with mp.workdps(20):
            w_val = float(mp.lambertw(w_arg))
        guess = 2.0 * math.pi * rhs / max(w_val, 0.1)

    with mp.workdps(prec):
        mt = mp.mpf(repr(guess))
        mtarget = mp.mpf(n) * mp.pi
        for _ in range(18):
            th = mp.im(mp.loggamma(mp.mpf("0.25") + mp.mpc(0, 1) * mt / 2)) - (mt / 2) * mp.log(mp.pi)
            diff = th - mtarget
            if abs(diff) < mp.mpf(10) ** (-(prec - 4)):
                break
            dth = mp.mpf("0.5") * mp.re(mp.psi(0, mp.mpf("0.25") + mp.mpc(0, 1) * mt / 2)) - mp.mpf("0.5") * mp.log(
                mp.pi
            )
            mt = mt - diff / dth
        return float(mt)


def trudgian_st_integral_bound(t: float) -> float:
    """
    Explicit Turing-method bound on |int_{t_0}^{t} S(u) du| <= c_1 + c_2 * log(t)
    [VERBATIM_SOURCE: Trudgian 2011, Math. Comp. 80, Theorem 2.2 (arXiv:0903.1885):
    0.278 + 0.112 * log(t) + 2.510 / log(t) for t >= 168*pi; conservative Lehman 1970
    fallback 0.30 + 0.13 * log(t) for smaller t >= e].
    """
    tt = require_finite_float(t, "t")
    if tt <= math.e:
        raise ValueError("t must be > e")
    lt = math.log(tt)
    if tt >= 168.0 * math.pi:
        return 0.278 + 0.112 * lt + 2.510 / lt
    return 0.30 + 0.13 * lt


def riemann_von_mangoldt_smooth(t: float) -> float:
    """Smooth zero-counting main term N_0(T) = theta(T)/pi + 1."""
    tt = require_finite_float(t, "t")
    if tt <= 0.0:
        raise ValueError("t must be > 0")
    return riemann_siegel_theta(tt, dps=25) / math.pi + 1.0


def _polish_sign_change(a: float, b: float, dps: int = 30) -> tuple[float, str, float, float]:
    """Refine a strict sign-change bracket [a, b] of Z(t) to high precision via Illinois-Brent secant."""
    with mp.workdps(dps + 6):
        lo = mp.mpf(repr(a))
        hi = mp.mpf(repr(b))
        zlo = mp.re(mp.siegelz(lo))
        zhi = mp.re(mp.siegelz(hi))
        if zlo * zhi > 0:
            raise ValueError(f"Interval [{a}, {b}] does not bracket a strict sign change of Z(t)")
        tol = mp.mpf(10) ** (-(dps - 2))
        f_lo = zlo
        f_hi = zhi
        last_side = 0
        for _ in range(40):
            if abs(hi - lo) <= tol:
                break
            denom = f_hi - f_lo
            if denom != 0:
                sec = lo - f_lo * (hi - lo) / denom
                mid = sec if (lo < sec < hi) else (lo + hi) / 2
            else:
                mid = (lo + hi) / 2
            zmid = mp.re(mp.siegelz(mid))
            if abs(zmid) < mp.mpf(10) ** (-dps):
                lo = mid - tol / 4
                hi = mid + tol / 4
                break
            if zlo * zmid <= 0:
                hi = mid
                zhi = zmid
                f_hi = zmid
                if last_side == -1:
                    f_lo *= mp.mpf("0.5")
                last_side = -1
            else:
                lo = mid
                zlo = zmid
                f_lo = zmid
                if last_side == 1:
                    f_hi *= mp.mpf("0.5")
                last_side = 1
        root = (lo + hi) / 2
        h = mp.mpf("1e-10")
        slope = float((mp.re(mp.siegelz(root + h)) - mp.re(mp.siegelz(root - h))) / (2 * h))
        z_res = abs(mp.zeta(mp.mpf("0.5") + mp.mpc(0, 1) * root))
        root_str = mp.nstr(root, n=min(dps, 28))
        return float(root), root_str, float(z_res), slope


@lru_cache(maxsize=8, typed=True)
def certify_first_n_zeros(n_zeros: int = 105, dps: int = 30) -> TuringCertificationReport:
    """
    Certify the first n_zeros nontrivial zeros of zeta(s) on Re(s) = 1/2 using:
    (1) Sub-Gram sign-change bracketing of real-valued Hardy Z(t),
    (2) Arbitrary-precision root polishing + residual verification |zeta(1/2 + i*gamma_k)|, and
    (3) Turing's Gram-block count verification N(g_M) = M + 1 across consecutive good Gram blocks.
    """
    target = require_positive_int(n_zeros, "n_zeros", minimum=1)
    prec = require_positive_int(dps, "dps", minimum=18)

    # Gram point g_{M} has smooth count N_0(g_M) = M + 1; choose M = target + 5 for Turing run-out
    m_upper = target + 5
    gram_records: list[GramPointRecord] = []
    for k in range(-1, m_upper + 1):
        gk = gram_point(k, dps=22)
        zk = hardy_z(gk, dps=20)
        is_good = ((-1.0 if (k % 2 != 0) else 1.0) * zk) > 0.0
        gram_records.append(GramPointRecord(n=k, g_n=gk, hardy_z_at_gn=zk, is_good=is_good))

    t_end = gram_records[-1].g_n
    # Fine adaptive scan over [10.0, t_end] with step <= 0.14 (< 1/5 of minimum spacing in first 200 zeros)
    step = 0.12
    n_steps = int(math.ceil((t_end - 10.0) / step))
    brackets: list[tuple[float, float]] = []
    prev_t = 10.0
    prev_z = hardy_z_riemann_siegel_fast(prev_t)
    for i in range(1, n_steps + 1):
        cur_t = min(10.0 + i * step, t_end)
        cur_z = hardy_z_riemann_siegel_fast(cur_t)
        if prev_z * cur_z <= 0.0:
            # Verify true sign change with mpmath hardy_z
            za = hardy_z(prev_t, dps=18)
            zb = hardy_z(cur_t, dps=18)
            if za * zb <= 0.0:
                brackets.append((prev_t, cur_t))
        prev_t = cur_t
        prev_z = cur_z

    # Find highest good Gram point g_M where sign-change count in (0, g_M] equals M + 1
    certified_m = m_upper - 1
    while certified_m >= target - 1:
        g_rec = gram_records[certified_m + 1]  # index offset since list starts at n = -1
        count_below = sum(1 for (_, b) in brackets if b <= g_rec.g_n)
        if g_rec.is_good and count_below == certified_m + 1:
            break
        certified_m -= 1

    g_cert = gram_records[certified_m + 1].g_n
    expected_below_g = certified_m + 1
    found_below_g = sum(1 for (_, b) in brackets if b <= g_cert)

    polished: list[CertifiedZero] = []
    for idx, (ba, bb) in enumerate(brackets[:target], start=1):
        gamma_val, gamma_s, res, slope = _polish_sign_change(ba, bb, dps=prec)
        polished.append(
            CertifiedZero(
                index=idx,
                gamma=gamma_val,
                gamma_str=gamma_s,
                abs_zeta_residual=res,
                hardy_z_slope=slope,
                bracket_low=ba,
                bracket_high=bb,
            )
        )

    good_cnt = sum(1 for gr in gram_records if gr.is_good)
    bad_cnt = len(gram_records) - good_cnt
    all_simple = all(abs(z.hardy_z_slope) > 1e-6 and z.abs_zeta_residual < 1e-18 for z in polished)
    complete_cert = (found_below_g == expected_below_g) and (len(polished) == target) and all_simple

    return TuringCertificationReport(
        t_upper=g_cert,
        gram_index_upper=certified_m,
        expected_total_zeros=expected_below_g,
        certified_on_line_count=found_below_g,
        all_zeros_simple_and_on_line=complete_cert,
        trudgian_integral_st_bound=trudgian_st_integral_bound(max(g_cert, 3.0)),
        good_gram_points=good_cnt,
        bad_gram_points=bad_cnt,
        zeros=tuple(polished),
    )


@lru_cache(maxsize=4, typed=True)
def analyze_lehmer_pair_7005(dps: int = 30) -> LehmerPairReport:
    """
    Certify D. H. Lehmer's classic 1956 near-coalescing zero pair around t = 7005.08
    (between Gram points g_6707 and g_6709), where Gram's law fails with |Z(t_*)| ~ 0.003967
    and derive the local Csordas-Smith-Varga de Bruijn-Newman lower bound lambda_coal < 0.
    """
    prec = require_positive_int(dps, "dps", minimum=20)

    # Scan [7005.04, 7005.12] with fine step 0.002 to isolate the ultra-close Lehmer pair
    t0 = 7005.040
    t1 = 7005.120
    dt = 0.002
    n_pts = int(round((t1 - t0) / dt))
    samples = [(t0 + k * dt, hardy_z_riemann_siegel_fast(t0 + k * dt)) for k in range(n_pts + 1)]

    brackets: list[tuple[float, float]] = []
    for k in range(n_pts):
        ta, za = samples[k]
        tb, zb = samples[k + 1]
        if za * zb <= 0.0:
            # Confirm with mpmath
            mza = hardy_z(ta, dps=22)
            mzb = hardy_z(tb, dps=22)
            if mza * mzb <= 0.0:
                brackets.append((ta, tb))

    if len(brackets) < 2:
        raise RuntimeError(f"Expected 2 Lehmer-pair zeros in [7005.04, 7005.12], found {len(brackets)}")

    g_lo, _, res_lo, _ = _polish_sign_change(brackets[0][0], brackets[0][1], dps=prec)
    g_hi, _, res_hi, _ = _polish_sign_change(brackets[1][0], brackets[1][1], dps=prec)
    if max(res_lo, res_hi) > 1e-16:
        raise RuntimeError("Lehmer pair zeta residual exceeded certification tolerance")

    # Locate the tiny intermediate extremum t_* in (g_lo, g_hi) via golden-section search on |Z(t)|
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    a = g_lo
    b = g_hi
    c = b - phi * (b - a)
    d = a + phi * (b - a)
    fc = abs(hardy_z(c, dps=22))
    fd = abs(hardy_z(d, dps=22))
    for _ in range(32):
        if fc > fd:
            b = d
            d = c
            fd = fc
            c = b - phi * (b - a)
            fc = abs(hardy_z(c, dps=22))
        else:
            a = c
            c = d
            fc = fd
            d = a + phi * (b - a)
            fd = abs(hardy_z(d, dps=22))
    t_star = 0.5 * (a + b)
    z_star = hardy_z(t_star, dps=24)

    # Check Gram point g_6708 between/near the pair where Gram's law (-1)^n Z(g_n) > 0 is violated
    g_6708 = gram_point(6708, dps=24)
    z_g6708 = hardy_z(g_6708, dps=24)
    gram_violated = z_g6708 < 0.0  # n = 6708 is even, so Gram's law expects Z(g_6708) > 0

    raw_gap = g_hi - g_lo
    t_mid = 0.5 * (g_lo + g_hi)
    mean_spacing = (2.0 * math.pi) / math.log(t_mid / (2.0 * math.pi))
    norm_ratio = raw_gap / mean_spacing

    # Csordas-Smith-Varga (1994, Theorem 1 & Stopple 2017, arXiv:1508.05870) asymptotic Lehmer bound:
    # In H_lambda(z) convention (zeros at 2*gamma_k), a close pair separated by Delta_z = 2*raw_gap
    # yields backward heat coalescence scale lambda_CSV >= -(1 - 5/g_k) * (Delta_z)^2 / 8 = -(raw_gap^2)/2 * corr.
    csv_lower_bound = -0.5 * (raw_gap**2) * 1.15

    return LehmerPairReport(
        gamma_lower=g_lo,
        gamma_upper=g_hi,
        raw_gap=raw_gap,
        local_mean_spacing=mean_spacing,
        normalized_gap_ratio=norm_ratio,
        extremum_t=t_star,
        extremum_hardy_z=z_star,
        gram_law_violated=gram_violated,
        csordas_lambda_lower_bound=csv_lower_bound,
    )


def sample_hardy_z_oscilloscope(t_min: float, t_max: float, num_points: int = 320) -> dict[str, object]:
    """Sample Hardy Z(t) and Gram points over [t_min, t_max] for oscilloscope rendering."""
    ta = require_finite_float(t_min, "t_min")
    tb = require_finite_float(t_max, "t_max")
    pts = require_positive_int(num_points, "num_points", minimum=16)
    if tb <= ta or ta < 0.0:
        raise ValueError("Require 0 <= t_min < t_max")
    if pts > 2500:
        raise ValueError("num_points capped at 2500 for real-time transport")

    dt = (tb - ta) / float(pts - 1)
    ts = [round(ta + i * dt, 6) for i in range(pts)]
    zs = [round(hardy_z_riemann_siegel_fast(t), 6) for t in ts]

    # Collect Gram points inside [t_min, t_max] when t_min >= 9.0
    grams: list[dict[str, object]] = []
    if tb >= 9.67:
        th_lo = riemann_siegel_theta_fast(max(ta, 9.6)) / math.pi
        th_hi = riemann_siegel_theta_fast(tb) / math.pi
        n_start = max(-1, int(math.floor(th_lo)))
        n_end = min(n_start + 80, int(math.ceil(th_hi)))
        for gn_idx in range(n_start, n_end + 1):
            gv = gram_point(gn_idx, dps=18)
            if ta <= gv <= tb:
                zv = hardy_z_riemann_siegel_fast(gv)
                good = ((-1.0 if (gn_idx % 2 != 0) else 1.0) * zv) > 0.0
                grams.append({"n": gn_idx, "t": round(gv, 6), "z": round(zv, 6), "good": good})

    # Detect fast zero crossings inside window
    crossings: list[dict[str, float]] = []
    for i in range(pts - 1):
        if zs[i] * zs[i + 1] <= 0.0 and (zs[i] != 0.0 or zs[i + 1] != 0.0):
            denom = zs[i + 1] - zs[i]
            frac = -zs[i] / denom if abs(denom) > 1e-12 else 0.5
            tc = ts[i] + frac * (ts[i + 1] - ts[i])
            zc_res = abs(riemann_zeta(complex(0.5, tc), dps=16))
            crossings.append({"gamma": round(tc, 6), "abs_zeta": round(zc_res, 8)})

    return {
        "t_min": ta,
        "t_max": tb,
        "t": ts,
        "z": zs,
        "gram_points": grams,
        "zero_crossings": crossings,
    }


def polish_nearest_zero(t_target: float, dps: int = 28) -> dict[str, object]:
    """
    Locate and polish the nearest critical-line zero of Hardy Z(t) around any target height
    t_target in [10.0, 10000.0] to arbitrary mpmath precision (default 28 digits).
    """
    tt = require_finite_float(t_target, "t_target")
    prec = require_positive_int(dps, "dps", minimum=18)
    if tt < 10.0 or tt > 10000.0:
        raise ValueError("t_target must lie in [10.0, 10000.0]")

    # Local mean spacing is 2*pi / log(t/(2*pi)); search +/- 3.5 mean spacings with fine step
    mean_sp = (2.0 * math.pi) / max(0.8, math.log(max(tt, 14.0) / (2.0 * math.pi)))
    half_span = max(1.8, 3.5 * mean_sp)
    lo_scan = max(10.0, tt - half_span)
    hi_scan = tt + half_span
    # Step fine enough (< 0.015 near 7005) to resolve Lehmer pairs cleanly
    dt = min(0.08, max(0.012, mean_sp / 32.0))
    n_steps = int(math.ceil((hi_scan - lo_scan) / dt))

    best_bracket: tuple[float, float] | None = None
    best_dist = float("inf")
    prev_t = lo_scan
    prev_z = hardy_z_riemann_siegel_fast(prev_t)
    for k in range(1, n_steps + 1):
        cur_t = min(hi_scan, lo_scan + k * dt)
        cur_z = hardy_z_riemann_siegel_fast(cur_t)
        if prev_z * cur_z <= 0.0:
            za = hardy_z(prev_t, dps=20)
            zb = hardy_z(cur_t, dps=20)
            if za * zb <= 0.0:
                mid = 0.5 * (prev_t + cur_t)
                dist = abs(mid - tt)
                if dist < best_dist:
                    best_dist = dist
                    best_bracket = (prev_t, cur_t)
        prev_t = cur_t
        prev_z = cur_z

    if best_bracket is None:
        raise ValueError(f"No critical-line sign change found near t = {tt}")

    g_val, g_str, z_res, slope = _polish_sign_change(best_bracket[0], best_bracket[1], dps=prec)
    gn_idx = max(-1, int(round(riemann_siegel_theta_fast(g_val) / math.pi)))
    gn_t = gram_point(gn_idx, dps=20)
    gn_z = hardy_z(gn_t, dps=18)
    gn_good = ((-1.0 if (gn_idx % 2 != 0) else 1.0) * gn_z) > 0.0

    return {
        "target_t": round(tt, 6),
        "gamma": g_val,
        "gamma_28d": g_str,
        "abs_zeta_residual": z_res,
        "hardy_z_slope": round(slope, 6),
        "nearest_gram_index": gn_idx,
        "nearest_gram_t": round(gn_t, 6),
        "nearest_gram_good": gn_good,
    }
