"""
Comprehensive PhD Reference Vector, Jacobian Sensitivity, Audit-Hook Firewall,
and CAD Manifold Euler Test Suite for the Clepsydrion Mathematical Kernel.
"""

from __future__ import annotations

import math
import socket
import urllib.request

import pytest

from clepsydrion.cad_relief_exporter import (
    export_critical_strip_dxf,
    export_watertight_binary_stl,
    verify_dxf_polyline_closure,
    verify_stl_manifold_euler,
)
from clepsydrion.gue_spectral import (
    analyze_gue_spacings,
    gue_wigner_cdf,
    gue_wigner_pdf,
    montgomery_pair_correlation_density,
)
from clepsydrion.heat_flow_lambda import (
    de_bruijn_newman_h_lambda,
    evaluate_clepsydrion_hypothesis,
    evolve_zeros_calogero_moser,
)
from clepsydrion.prime_explicit import (
    exact_chebyshev_psi,
    explicit_psi_truncated,
    schoenfeld_rh_bound,
    zero_density_exponents,
)
from clepsydrion.turing_certifier import (
    analyze_lehmer_pair_7005,
    certify_first_n_zeros,
    gram_point,
)
from clepsydrion.zeta_kernel import (
    completed_xi,
    critical_strip_relief_z,
    hardy_z,
    hardy_z_riemann_siegel_fast,
    riemann_zeta,
    riemann_zeta_fast,
)


def test_zeta_and_xi_closed_form_identities() -> None:
    assert abs(riemann_zeta(2.0, dps=35) - (math.pi**2) / 6.0) < 1e-15
    assert abs(riemann_zeta(4.0, dps=35) - (math.pi**4) / 90.0) < 1e-14
    assert abs(riemann_zeta(0.0, dps=35) - (-0.5)) < 1e-15
    assert abs(riemann_zeta(-1.0, dps=35) - (-1.0 / 12.0)) < 1e-15
    assert abs(riemann_zeta(-2.0, dps=35)) < 1e-15

    # Fast float64 Euler-Maclaurin vs arbitrary-precision mpmath inside critical strip
    for pt in (complex(0.5, 14.5), complex(0.3, 27.8), complex(0.75, 44.2), complex(-0.4, 9.1)):
        assert abs(riemann_zeta_fast(pt) - riemann_zeta(pt, dps=30)) < 1e-10

    # Completed xi functional equation xi(s) = xi(1 - s) and removable boundary values
    assert abs(completed_xi(0.0) - 0.5) < 1e-15
    assert abs(completed_xi(1.0) - 0.5) < 1e-15
    s_test = complex(0.27, 19.4)
    assert abs(completed_xi(s_test, dps=35) - completed_xi(1.0 - s_test, dps=35)) < 1e-15


def test_de_bruijn_newman_h0_matches_completed_xi() -> None:
    # H_0(z) = (1/8) * xi(1/2 + i*z/2) [Rodgers-Tao 2020, Eq. (1)-(2)]
    for t_val in (4.0, 10.5, 14.134725141734694):
        z_val = 2.0 * t_val
        h0 = de_bruijn_newman_h_lambda(z_val, lam=0.0, num_panels=280)
        xi_ref = 0.125 * completed_xi(complex(0.5, t_val), dps=30).real
        assert abs(h0 - xi_ref) < 1e-12


def test_turing_gram_block_certifies_first_105_zeros_and_lehmer_pair() -> None:
    assert abs(gram_point(-1, dps=25) - 9.6669080561) < 1e-8
    assert abs(gram_point(0, dps=25) - 17.8455995404) < 1e-8

    rep = certify_first_n_zeros(n_zeros=105, dps=28)
    assert rep.all_zeros_simple_and_on_line is True
    assert rep.certified_on_line_count == rep.expected_total_zeros
    assert len(rep.zeros) == 105
    assert abs(rep.zeros[0].gamma - 14.13472514173469379) < 1e-14
    assert abs(rep.zeros[1].gamma - 21.02203963877155499) < 1e-14
    assert abs(rep.zeros[99].gamma - 236.5242296658162058) < 1e-12
    assert max(z.abs_zeta_residual for z in rep.zeros) < 1e-18

    # Fast Riemann-Siegel vs mpmath Hardy Z(t)
    assert abs(hardy_z_riemann_siegel_fast(50.0) - hardy_z(50.0, dps=25)) < 2e-3

    # Lehmer pair near t = 7005.08
    lehmer = analyze_lehmer_pair_7005(dps=28)
    assert abs(lehmer.gamma_lower - 7005.06286617) < 1e-5
    assert abs(lehmer.gamma_upper - 7005.10056467) < 1e-5
    assert 0.037 < lehmer.raw_gap < 0.038
    assert lehmer.normalized_gap_ratio < 0.05
    assert lehmer.gram_law_violated is True
    assert abs(lehmer.extremum_hardy_z) < 0.005
    assert lehmer.csordas_lambda_lower_bound < 0.0


def test_clepsydrion_falsifiable_hypothesis_h1_and_gue_cdf_derivative() -> None:
    # Verify exact closed-form derivative d/ds F_GUE(s) == p_GUE(s)
    s0 = 1.15
    eps = 1e-5
    num_deriv = (gue_wigner_cdf(s0 + eps) - gue_wigner_cdf(s0 - eps)) / (2.0 * eps)
    assert abs(num_deriv - gue_wigner_pdf(s0)) < 1e-10
    assert abs(montgomery_pair_correlation_density(0.0)) < 1e-15
    assert abs(montgomery_pair_correlation_density(1.0) - 1.0) < 1e-15

    receipt = evaluate_clepsydrion_hypothesis(n_zeros=105)
    assert receipt.h1a_lehmer_stiffness_positive is True
    assert receipt.h1a_lambda_coalescence_negative is True
    assert receipt.h1b_gue_dominates_poisson is True
    assert receipt.h1c_l2_monotone_convergence is True
    assert receipt.h1c_schoenfeld_satisfied is True
    assert abs(receipt.h1c_guth_maynard_gain_pct - (100.0 / 26.0)) < 1e-3
    assert receipt.all_clauses_corroborated is True


def test_jacobian_plus_minus_15_percent_sensitivity_zero_dead_inputs() -> None:
    # +/-15% perturbation Jacobian audit confirming strictly non-zero sensitivity on all primary inputs
    base_sig, base_t = 0.42, 18.5
    r_lo = critical_strip_relief_z(base_sig * 0.85, base_t, eps=1e-6, detrend_decay=True)
    r_hi = critical_strip_relief_z(base_sig * 1.15, base_t, eps=1e-6, detrend_decay=True)
    assert abs(r_hi - r_lo) > 1e-3

    t_lo = critical_strip_relief_z(base_sig, base_t * 0.85, eps=1e-6, detrend_decay=True)
    t_hi = critical_strip_relief_z(base_sig, base_t * 1.15, eps=1e-6, detrend_decay=True)
    assert abs(t_hi - t_lo) > 1e-3

    gammas = [14.13472514, 21.02203964, 25.01085758, 30.42487613, 32.93506159]
    p_lo = explicit_psi_truncated(100.0 * 0.85, gammas, k_terms=5)
    p_hi = explicit_psi_truncated(100.0 * 1.15, gammas, k_terms=5)
    assert abs(p_hi - p_lo) > 1.0

    s_lo = schoenfeld_rh_bound(120.0 * 0.85)
    s_hi = schoenfeld_rh_bound(120.0 * 1.15)
    assert s_hi > s_lo > 0.0

    e_lo = evolve_zeros_calogero_moser(gammas, lam_target=0.10 * 0.85, steps=30)
    e_hi = evolve_zeros_calogero_moser(gammas, lam_target=0.10 * 1.15, steps=30)
    assert (e_hi[1] - e_hi[0]) > (e_lo[1] - e_lo[0])

    z_lo = zero_density_exponents(0.80 * 0.85)["guth_maynard_2024"]
    z_hi = zero_density_exponents(0.80 * 1.15)["guth_maynard_2024"]
    assert z_lo > z_hi

    assert exact_chebyshev_psi(20.0) > exact_chebyshev_psi(15.0)
    gue_rep = analyze_gue_spacings([14.1347, 21.0220, 25.0109, 30.4249, 32.9351, 37.5862])
    assert gue_rep.mean_unfolded_spacing > 0.99


def test_ieee754_input_guards_and_zero_network_audithook() -> None:
    with pytest.raises(TypeError):
        riemann_zeta(True)
    with pytest.raises(ValueError):
        riemann_zeta(float("nan"))
    with pytest.raises(ValueError):
        riemann_zeta(float("inf"))
    with pytest.raises(ValueError):
        riemann_zeta(1.0)
    with pytest.raises(TypeError):
        gram_point(False)

    # Outbound network calls inside the sealed kernel MUST raise PermissionError
    with pytest.raises(PermissionError):
        urllib.request.urlopen("https://example.com", timeout=1)
    with pytest.raises(PermissionError):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.connect(("93.184.216.34", 80))
        finally:
            s.close()


def test_stl_watertight_manifold_euler_and_dxf_closed_polylines() -> None:
    stl_bytes = export_watertight_binary_stl(t_min=12.0, t_max=36.0, n_sigma=15, n_t=25)
    stl_audit = verify_stl_manifold_euler(stl_bytes)
    assert stl_audit.euler_characteristic == 2
    assert stl_audit.boundary_edges == 0
    assert stl_audit.non_manifold_edges == 0
    assert stl_audit.is_watertight_genus_zero is True

    dxf_text = export_critical_strip_dxf(t_min=12.0, t_max=36.0, n_sigma=15, n_t=25)
    dxf_audit = verify_dxf_polyline_closure(dxf_text)
    assert dxf_audit.is_valid is True
    assert dxf_audit.total_polylines == dxf_audit.closed_polylines
    assert dxf_audit.has_eof_marker is True
