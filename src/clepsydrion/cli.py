"""
Command-Line Interface and Empirical Monograph Data Exporter for Clepsydrion.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from dataclasses import asdict

from clepsydrion.cad_relief_exporter import (
    export_critical_strip_dxf,
    export_watertight_binary_stl,
    verify_dxf_polyline_closure,
    verify_stl_manifold_euler,
)
from clepsydrion.gue_spectral import analyze_gue_spacings, montgomery_pair_correlation_density
from clepsydrion.heat_flow_lambda import (
    de_bruijn_newman_h_lambda,
    evaluate_clepsydrion_hypothesis,
    evolve_zeros_calogero_moser,
)
from clepsydrion.prime_explicit import synthesize_prime_staircase, zero_density_curve
from clepsydrion.turing_certifier import (
    analyze_lehmer_pair_7005,
    certify_first_n_zeros,
    sample_hardy_z_oscilloscope,
)


def generate_empirical_monograph_dataset(out_path: pathlib.Path) -> dict[str, object]:
    """Export deterministic verified empirical datasets for Phase 4 pgfplots and calibration tables."""
    cert = certify_first_n_zeros(n_zeros=120, dps=28)
    gammas = [z.gamma for z in cert.zeros]
    lehmer = analyze_lehmer_pair_7005(dps=28)
    gue = analyze_gue_spacings(gammas, num_bins=14, s_max=2.8)
    hyp = evaluate_clepsydrion_hypothesis(n_zeros=105)

    osc_low = sample_hardy_z_oscilloscope(10.0, 52.0, num_points=220)
    osc_lehmer = sample_hardy_z_oscilloscope(7005.04, 7005.12, num_points=161)

    psi_k10 = synthesize_prime_staircase(gammas, x_min=2.0, x_max=80.0, k_terms=10, num_samples=160)
    psi_k100 = synthesize_prime_staircase(gammas, x_min=2.0, x_max=80.0, k_terms=100, num_samples=160)

    rmse_by_k = []
    for kv in (5, 10, 20, 40, 60, 80, 100, 120):
        rep_k = synthesize_prime_staircase(gammas, x_min=74.0, x_max=300.0, k_terms=kv, num_samples=180)
        rmse_by_k.append({"k": kv, "rmse": round(rep_k.l2_truncation_rmse, 6)})

    zd_curve = zero_density_curve(num_points=26)
    pair_corr = [
        {"alpha": round(0.05 * i, 3), "r2": round(montgomery_pair_correlation_density(0.05 * i), 6)} for i in range(41)
    ]

    # Lehmer pair gap evolution across lambda in [-0.0008, 0.22]
    local_cluster = [
        lehmer.gamma_lower - 1.65,
        lehmer.gamma_lower - 0.82,
        lehmer.gamma_lower,
        lehmer.gamma_upper,
        lehmer.gamma_upper + 0.79,
        lehmer.gamma_upper + 1.62,
    ]
    lehmer_flow = []
    for lam_v in (-0.0006, -0.0003, 0.0, 0.02, 0.05, 0.10, 0.15, 0.20, 0.22):
        ev = evolve_zeros_calogero_moser(local_cluster, lam_target=lam_v, steps=120)
        lehmer_flow.append({"lambda": lam_v, "gap": round(ev[3] - ev[2], 7)})

    # H_lambda(2*t) profile near first zero gamma_1 = 14.134725
    h_profiles = []
    for tv in [13.5 + 0.1 * k for k in range(16)]:
        h_profiles.append(
            {
                "t": round(tv, 3),
                "h_neg": round(de_bruijn_newman_h_lambda(2.0 * tv, -0.08, 200) * 1e8, 6),
                "h_zero": round(de_bruijn_newman_h_lambda(2.0 * tv, 0.0, 200) * 1e8, 6),
                "h_pos": round(de_bruijn_newman_h_lambda(2.0 * tv, 0.20, 200) * 1e8, 6),
            }
        )

    stl_bytes = export_watertight_binary_stl(t_min=10.0, t_max=52.0, n_sigma=25, n_t=65)
    stl_audit = verify_stl_manifold_euler(stl_bytes)
    dxf_text = export_critical_strip_dxf(
        t_min=10.0,
        t_max=52.0,
        n_sigma=21,
        n_t=61,
        certified_gammas=tuple(gammas[:15]),
    )
    dxf_audit = verify_dxf_polyline_closure(dxf_text)

    dataset: dict[str, object] = {
        "certification": {
            "t_upper": round(cert.t_upper, 8),
            "gram_index_upper": cert.gram_index_upper,
            "expected_total_zeros": cert.expected_total_zeros,
            "certified_on_line_count": cert.certified_on_line_count,
            "all_zeros_simple_and_on_line": cert.all_zeros_simple_and_on_line,
            "trudgian_integral_st_bound": round(cert.trudgian_integral_st_bound, 6),
            "good_gram_points": cert.good_gram_points,
            "bad_gram_points": cert.bad_gram_points,
            "first_12_zeros": [asdict(z) for z in cert.zeros[:12]],
        },
        "lehmer_pair_7005": asdict(lehmer),
        "hypothesis_h1": asdict(hyp),
        "gue_spectral": asdict(gue),
        "pair_correlation": pair_corr,
        "oscilloscope_low": osc_low,
        "oscilloscope_lehmer": osc_lehmer,
        "prime_staircase_k10": {
            "x": psi_k10.samples_x,
            "exact": psi_k10.exact_psi,
            "approx": psi_k10.explicit_psi_k,
        },
        "prime_staircase_k100": {
            "x": psi_k100.samples_x,
            "exact": psi_k100.exact_psi,
            "approx": psi_k100.explicit_psi_k,
            "schoenfeld": psi_k100.schoenfeld_envelope,
        },
        "explicit_rmse_by_k": rmse_by_k,
        "zero_density_curve": zd_curve,
        "lehmer_heat_flow": lehmer_flow,
        "h_lambda_first_zero": h_profiles,
        "cad_topology": {
            "stl_bytes": len(stl_bytes),
            "stl_audit": asdict(stl_audit),
            "dxf_bytes": len(dxf_text.encode("utf-8")),
            "dxf_audit": asdict(dxf_audit),
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(dataset, indent=2) + "\n", encoding="utf-8", newline="\n")
    return dataset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="clepsydrion", description="Clepsydrion Analytic & CAD CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cert = sub.add_parser("certify", help="Certify first N critical-line zeros via Turing Gram blocks")
    p_cert.add_argument("--zeros", type=int, default=105)

    sub.add_parser("lehmer", help="Analyze Lehmer near-counterexample pair near t = 7005.08")

    p_hyp = sub.add_parser("hypothesis", help="Evaluate Conjecture H-1 and export monograph dataset")
    p_hyp.add_argument("--out", type=str, default="data/empirical_results.json")

    p_cad = sub.add_parser("export-cad", help="Export watertight .STL and closed-polyline .DXF relief")
    p_cad.add_argument("--stl", type=str, default="exports/Clepsydrion_CriticalStrip_Relief.stl")
    p_cad.add_argument("--dxf", type=str, default="exports/Clepsydrion_CriticalStrip_Relief.dxf")

    p_srv = sub.add_parser("serve", help="Run loopback 127.0.0.1 Subvenyx 4D Cryo CAD Studio server")
    p_srv.add_argument("--host", type=str, default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)

    if args.cmd == "certify":
        rep = certify_first_n_zeros(n_zeros=int(args.zeros), dps=28)
        print(
            json.dumps(
                {
                    "certified_zeros": len(rep.zeros),
                    "t_upper": rep.t_upper,
                    "all_simple_and_on_line": rep.all_zeros_simple_and_on_line,
                    "gamma_1": rep.zeros[0].gamma_str,
                    "gamma_last": rep.zeros[-1].gamma_str,
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "lehmer":
        print(json.dumps(asdict(analyze_lehmer_pair_7005(dps=28)), indent=2))
        return 0

    if args.cmd == "hypothesis":
        out_p = pathlib.Path(str(args.out))
        ds = generate_empirical_monograph_dataset(out_p)
        print(json.dumps({"saved": str(out_p.name), "hypothesis_h1": ds["hypothesis_h1"]}, indent=2))
        return 0

    if args.cmd == "export-cad":
        stl_p = pathlib.Path(str(args.stl))
        dxf_p = pathlib.Path(str(args.dxf))
        stl_p.parent.mkdir(parents=True, exist_ok=True)
        dxf_p.parent.mkdir(parents=True, exist_ok=True)
        stl_b = export_watertight_binary_stl()
        dxf_t = export_critical_strip_dxf()
        stl_p.write_bytes(stl_b)
        dxf_p.write_text(dxf_t, encoding="utf-8", newline="\n")
        print(
            json.dumps(
                {
                    "stl_audit": asdict(verify_stl_manifold_euler(stl_b)),
                    "dxf_audit": asdict(verify_dxf_polyline_closure(dxf_t)),
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "serve":
        from clepsydrion.http_app import run_server

        run_server(host=str(args.host), port=int(args.port))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
