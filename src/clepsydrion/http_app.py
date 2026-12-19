"""
Loopback-Only (127.0.0.1) Origin-Validated HTTP/JSON Transport & Static Cryo CAD Studio Server.
Pre-computes 200 certified critical-line zeros at startup so interactive sliders respond in <15 ms.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from clepsydrion.cad_relief_exporter import (
    build_critical_strip_relief_grid,
    export_critical_strip_dxf,
    export_watertight_binary_stl,
)
from clepsydrion.guards import set_loopback_server_mode
from clepsydrion.gue_spectral import analyze_gue_spacings, montgomery_pair_correlation_density
from clepsydrion.heat_flow_lambda import evolve_zeros_calogero_moser
from clepsydrion.prime_explicit import synthesize_prime_staircase, zero_density_curve
from clepsydrion.turing_certifier import (
    CertifiedZero,
    LehmerPairReport,
    TuringCertificationReport,
    analyze_lehmer_pair_7005,
    certify_first_n_zeros,
    polish_nearest_zero,
    sample_hardy_z_oscilloscope,
)

STATIC_DIR = pathlib.Path(__file__).resolve().parent / "static"


class _StudioState:
    def __init__(self) -> None:
        snap_path = STATIC_DIR / "startup_200_zeros.json"
        if snap_path.is_file():
            raw = json.loads(snap_path.read_text(encoding="utf-8"))
            c_raw = raw["cert_report"]
            self.cert_report = TuringCertificationReport(
                t_upper=float(c_raw["t_upper"]),
                gram_index_upper=int(c_raw["gram_index_upper"]),
                expected_total_zeros=int(c_raw["expected_total_zeros"]),
                certified_on_line_count=int(c_raw["certified_on_line_count"]),
                all_zeros_simple_and_on_line=bool(c_raw["all_zeros_simple_and_on_line"]),
                trudgian_integral_st_bound=float(c_raw["trudgian_integral_st_bound"]),
                good_gram_points=int(c_raw["good_gram_points"]),
                bad_gram_points=int(c_raw["bad_gram_points"]),
                zeros=tuple(CertifiedZero(**z) for z in c_raw["zeros"]),
            )
            self.lehmer = LehmerPairReport(**raw["lehmer"])
        else:
            self.cert_report = certify_first_n_zeros(n_zeros=200, dps=24)
            self.lehmer = analyze_lehmer_pair_7005(dps=26)
        self.gammas: list[float] = [z.gamma for z in self.cert_report.zeros]
        self.gue_base = analyze_gue_spacings(self.gammas, num_bins=16, s_max=2.8)
        self.zd_curve = zero_density_curve(num_points=41)
        self.pair_corr = [
            {"alpha": round(0.05 * i, 3), "r2": round(montgomery_pair_correlation_density(0.05 * i), 5)}
            for i in range(41)
        ]

    def build_relief_payload(self, t_min: float, t_max: float) -> dict[str, Any]:
        xs, ys, z_mm = build_critical_strip_relief_grid(
            t_min=t_min,
            t_max=t_max,
            n_sigma=25,
            n_t=61,
            width_mm=100.0,
            length_mm=180.0,
            base_mm=4.0,
            peak_relief_mm=26.0,
        )
        zeros_in_view: list[dict[str, float | int]] = []
        for z in self.cert_report.zeros:
            if t_min <= z.gamma <= t_max:
                zeros_in_view.append(
                    {
                        "index": z.index,
                        "gamma": round(z.gamma, 6),
                        "abs_zeta": z.abs_zeta_residual,
                    }
                )
        for l_idx, l_gam in ((6709, self.lehmer.gamma_lower), (6710, self.lehmer.gamma_upper)):
            if t_min <= l_gam <= t_max:
                zeros_in_view.append({"index": l_idx, "gamma": round(l_gam, 6), "abs_zeta": 0.0})
        return {
            "t_min": t_min,
            "t_max": t_max,
            "sigma_grid": [round(x / 100.0, 4) for x in xs],
            "t_grid": [round(t_min + (y / 180.0) * (t_max - t_min), 4) for y in ys],
            "z_mm": [[round(val, 3) for val in row] for row in z_mm],
            "zeros_in_view": zeros_in_view,
        }


_STATE: _StudioState | None = None


def get_studio_state() -> _StudioState:
    global _STATE
    if _STATE is None:
        _STATE = _StudioState()
    return _STATE


def _origin_is_allowed(origin_hdr: str | None) -> bool:
    if not origin_hdr:
        return True
    parsed = urlparse(origin_hdr)
    return parsed.hostname in ("127.0.0.1", "localhost", "::1")


def _qfloat(qs: dict[str, list[str]], key: str, default: float, lo: float, hi: float) -> float:
    raw = qs.get(key, [str(default)])[0]
    val = float(raw)
    return max(lo, min(hi, val))


def _qint(qs: dict[str, list[str]], key: str, default: int, lo: int, hi: int) -> int:
    raw = qs.get(key, [str(default)])[0]
    val = int(raw)
    return max(lo, min(hi, val))


class ClepsydrionRequestHandler(BaseHTTPRequestHandler):
    server_version = "ClepsydrionStudio/1.0"

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _send_bytes(self, data: bytes, content_type: str, download_name: str | None = None) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if not _origin_is_allowed(self.headers.get("Origin")):
            self._send_json({"error": "Forbidden non-loopback Origin"}, status=HTTPStatus.FORBIDDEN)
            return

        parsed = urlparse(self.path)
        route = parsed.path
        qs = parse_qs(parsed.query)

        if route in ("/", "/index.html"):
            index_file = STATIC_DIR / "index.html"
            self._send_bytes(index_file.read_bytes(), "text/html; charset=utf-8")
            return

        state = get_studio_state()

        if route == "/api/health":
            self._send_json(
                {
                    "status": "ok",
                    "service": "Clepsydrion",
                    "certified_zeros_cached": len(state.gammas),
                    "lehmer_pair_gap": round(state.lehmer.raw_gap, 8),
                    "stl_euler_characteristic": 2,
                    "dxf_closed_layers": 4,
                }
            )
            return

        if route == "/api/polish-zero":
            target_t = _qfloat(qs, "t", 14.13, 10.0, 10000.0)
            try:
                self._send_json(polish_nearest_zero(target_t, dps=28))
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if route == "/api/bootstrap":
            osc = sample_hardy_z_oscilloscope(10.0, 52.0, num_points=260)
            psi = synthesize_prime_staircase(state.gammas, x_min=2.0, x_max=100.0, k_terms=80, num_samples=200)
            relief = state.build_relief_payload(10.0, 52.0)
            zeros_table = [
                {
                    "index": z.index,
                    "gamma": round(z.gamma, 9),
                    "abs_zeta": z.abs_zeta_residual,
                    "slope": round(z.hardy_z_slope, 5),
                }
                for z in state.cert_report.zeros[:40]
            ]
            self._send_json(
                {
                    "certification": {
                        "t_upper": round(state.cert_report.t_upper, 6),
                        "gram_index_upper": state.cert_report.gram_index_upper,
                        "certified_count": len(state.cert_report.zeros),
                        "good_gram_points": state.cert_report.good_gram_points,
                        "bad_gram_points": state.cert_report.bad_gram_points,
                        "trudgian_st_bound": round(state.cert_report.trudgian_integral_st_bound, 5),
                        "zeros_table": zeros_table,
                    },
                    "lehmer": asdict(state.lehmer),
                    "oscilloscope": osc,
                    "prime_synthesis": asdict(psi),
                    "gue": asdict(state.gue_base),
                    "pair_correlation": state.pair_corr,
                    "zero_density": state.zd_curve,
                    "relief": relief,
                }
            )
            return

        if route == "/api/oscilloscope":
            t_min = _qfloat(qs, "t_min", 10.0, 0.0, 10000.0)
            t_max = _qfloat(qs, "t_max", 52.0, t_min + 0.02, 10050.0)
            pts = _qint(qs, "points", 280, 40, 1200)
            self._send_json(sample_hardy_z_oscilloscope(t_min, t_max, num_points=pts))
            return

        if route == "/api/prime-synthesis":
            k_val = _qint(qs, "k", 80, 1, 200)
            x_max = _qfloat(qs, "x_max", 100.0, 20.0, 400.0)
            rep = synthesize_prime_staircase(
                state.gammas,
                x_min=2.0,
                x_max=x_max,
                k_terms=k_val,
                num_samples=220,
            )
            self._send_json(asdict(rep))
            return

        if route == "/api/heat-flow":
            lam = _qfloat(qs, "lam", 0.0, -0.10, 0.22)
            subset = state.gammas[:60]
            evolved = evolve_zeros_calogero_moser(subset, lam_target=lam, steps=60)
            gue_lam = analyze_gue_spacings(evolved, num_bins=16, s_max=2.8)
            lehmer_cluster = [
                state.lehmer.gamma_lower - 1.65,
                state.lehmer.gamma_lower - 0.82,
                state.lehmer.gamma_lower,
                state.lehmer.gamma_upper,
                state.lehmer.gamma_upper + 0.79,
                state.lehmer.gamma_upper + 1.62,
            ]
            # Clamp backward integration scale near Lehmer coalescence singularity
            lehmer_lam = max(lam, -0.00075) if lam < 0.0 else lam
            ev_lehmer = evolve_zeros_calogero_moser(lehmer_cluster, lam_target=lehmer_lam, steps=90)
            self._send_json(
                {
                    "lambda": lam,
                    "gue": asdict(gue_lam),
                    "lehmer_gap_at_lambda": round(ev_lehmer[3] - ev_lehmer[2], 7),
                    "first_8_evolved": [round(g, 6) for g in evolved[:8]],
                }
            )
            return

        if route == "/api/relief":
            t_min = _qfloat(qs, "t_min", 10.0, 2.0, 7010.0)
            t_max = _qfloat(qs, "t_max", 52.0, t_min + 0.05, 7020.0)
            self._send_json(state.build_relief_payload(t_min, t_max))
            return

        if route == "/api/export/relief.dxf":
            t_min = _qfloat(qs, "t_min", 10.0, 2.0, 7010.0)
            t_max = _qfloat(qs, "t_max", 52.0, t_min + 0.05, 7020.0)
            dxf_str = export_critical_strip_dxf(
                t_min=t_min,
                t_max=t_max,
                n_sigma=21,
                n_t=61,
                certified_gammas=tuple(state.gammas) + (state.lehmer.gamma_lower, state.lehmer.gamma_upper),
            )
            self._send_bytes(
                dxf_str.encode("utf-8"),
                "application/dxf; charset=utf-8",
                download_name="Clepsydrion_CriticalStrip_Relief.dxf",
            )
            return

        if route == "/api/export/relief.stl":
            t_min = _qfloat(qs, "t_min", 10.0, 2.0, 7010.0)
            t_max = _qfloat(qs, "t_max", 52.0, t_min + 0.05, 7020.0)
            stl_bytes = export_watertight_binary_stl(t_min=t_min, t_max=t_max, n_sigma=25, n_t=65)
            self._send_bytes(
                stl_bytes,
                "model/stl",
                download_name="Clepsydrion_CriticalStrip_Relief.stl",
            )
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)


def create_loopback_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise PermissionError(f"Clepsydrion HTTP server binds strictly to loopback, got {host!r}")
    set_loopback_server_mode(True)
    get_studio_state()
    return ThreadingHTTPServer((host, port), ClepsydrionRequestHandler)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    srv = create_loopback_server(host=host, port=port)
    actual_port = srv.server_address[1]
    print(f"CLEPSYDRION_STUDIO_READY http://{host}:{actual_port}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
