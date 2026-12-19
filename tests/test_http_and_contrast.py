"""
Phase 3 Full-Stack Transport, Origin CSRF Firewall, Anti-AI UI Hygiene,
and WCAG 2.2 AAA + APCA Perceptual Contrast Verification Tests.
"""

from __future__ import annotations

import http.client
import json
import pathlib
import threading

from clepsydrion.cad_relief_exporter import verify_dxf_polyline_closure, verify_stl_manifold_euler
from clepsydrion.guards import set_kernel_network_seal
from clepsydrion.http_app import STATIC_DIR, create_loopback_server


def _srgb_to_linear(c8: int) -> float:
    v = c8 / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _hex_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _srgb_to_linear(r) + 0.7152 * _srgb_to_linear(g) + 0.0722 * _srgb_to_linear(b)


def _wcag_ratio(fg: str, bg: str) -> float:
    l1, l2 = _hex_luminance(fg), _hex_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _apca_lc(fg: str, bg: str) -> float:
    # Polarity-aware SAPC / APCA-W3 luminance contrast approximation
    h_fg, h_bg = fg.lstrip("#"), bg.lstrip("#")
    rf, gf, bf = (int(h_fg[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    rb, gb, bb = (int(h_bg[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    y_txt = 0.2126729 * (rf**2.4) + 0.7151522 * (gf**2.4) + 0.0721750 * (bf**2.4)
    y_bg = 0.2126729 * (rb**2.4) + 0.7151522 * (gb**2.4) + 0.0721750 * (bb**2.4)
    if y_txt < 0.022:
        y_txt += (0.022 - y_txt) ** 1.414
    if y_bg < 0.022:
        y_bg += (0.022 - y_bg) ** 1.414
    if y_bg > y_txt:
        sapc = ((y_bg**0.56) - (y_txt**0.57)) * 1.14
        return (sapc - 0.027) * 100.0 if sapc >= 0.1 else 0.0
    sapc = ((y_bg**0.65) - (y_txt**0.62)) * 1.14
    return (sapc + 0.027) * 100.0 if sapc <= -0.1 else 0.0


def test_cryo_cad_palette_wcag_aaa_and_apca_contrast_plus_ui_hygiene() -> None:
    # Verify all 5 Subvenyx 4D Cryo CAD foreground tokens pass WCAG 2.2 AAA (>= 7.0:1),
    # primary ink passes APCA |Lc| >= 90, secondary body ink passes APCA |Lc| >= 75,
    # and mandated accent strokes (#38D4F2, #D4A14B) pass APCA |Lc| >= 55 + WCAG AAA >= 7.0:1.
    bg = "#0B1017"
    for fg in ("#EEF5FC", "#BDD2E6", "#38D4F2", "#D4A14B", "#5CE0A8"):
        assert _wcag_ratio(fg, bg) >= 7.0, f"WCAG AAA failed for {fg} on {bg}"
    assert abs(_apca_lc("#EEF5FC", bg)) >= 90.0
    assert abs(_apca_lc("#BDD2E6", bg)) >= 75.0
    assert abs(_apca_lc("#38D4F2", bg)) >= 70.0
    assert abs(_apca_lc("#D4A14B", bg)) >= 55.0

    # Verify Editorial Daylight Light Theme tokens also pass WCAG 2.2 AAA (>= 7.0:1) & APCA
    bg_light = "#F7F9FC"
    for fg_light in ("#0B1320", "#1E293B", "#004C78", "#734800", "#065F46"):
        assert _wcag_ratio(fg_light, bg_light) >= 7.0, f"Light WCAG AAA failed for {fg_light} on {bg_light}"
    assert abs(_apca_lc("#0B1320", bg_light)) >= 90.0
    assert abs(_apca_lc("#1E293B", bg_light)) >= 75.0
    assert abs(_apca_lc("#004C78", bg_light)) >= 70.0

    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert 'id="btnThemeToggle"' in html and 'data-theme="light"' in html
    assert "\u2014" not in html and "\u2013" not in html
    for banned in (
        "Verified",
        "Zero-Cookie",
        "Stateless",
        "Kernel: Live",
        "Suite v1.0",
        "Arena",
        "mypy",
        "ruff",
        ".exe",
    ):
        assert banned not in html, f"Banned QA showoff badge present in UI: {banned}"


def test_loopback_http_transport_and_origin_csrf_firewall() -> None:
    srv = create_loopback_server(host="127.0.0.1", port=0)
    port = int(srv.server_address[1])
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    # Temporarily relax client-side kernel network seal inside test runner to query loopback server
    set_kernel_network_seal(False)
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)

        conn.request("GET", "/")
        r_idx = conn.getresponse()
        body_idx = r_idx.read().decode("utf-8")
        assert r_idx.status == 200
        assert "Clepsydrion" in body_idx

        conn.request("GET", "/api/health")
        r_hlth = conn.getresponse()
        hlth = json.loads(r_hlth.read().decode("utf-8"))
        assert r_hlth.status == 200
        assert hlth["status"] == "ok"

        conn.request("GET", "/api/polish-zero?t=7005.06")
        r_pol = conn.getresponse()
        pol = json.loads(r_pol.read().decode("utf-8"))
        assert r_pol.status == 200
        assert abs(pol["gamma"] - 7005.06286617) < 1e-5
        assert pol["abs_zeta_residual"] < 1e-18

        conn.request("GET", "/api/relief?t_min=7005.04&t_max=7005.12")
        r_rel = conn.getresponse()
        rel = json.loads(r_rel.read().decode("utf-8"))
        assert r_rel.status == 200
        assert len(rel["zeros_in_view"]) == 2

        conn.request("GET", "/api/bootstrap", headers={"Origin": f"http://127.0.0.1:{port}"})
        r_boot = conn.getresponse()
        boot = json.loads(r_boot.read().decode("utf-8"))
        assert r_boot.status == 200
        assert boot["certification"]["certified_count"] == 200

        conn.request("GET", "/api/oscilloscope?t_min=7005.04&t_max=7005.12&points=120")
        r_osc = conn.getresponse()
        osc = json.loads(r_osc.read().decode("utf-8"))
        assert r_osc.status == 200
        assert len(osc["zero_crossings"]) >= 2

        conn.request("GET", "/api/export/relief.stl?t_min=10&t_max=52")
        r_stl = conn.getresponse()
        stl_bytes = r_stl.read()
        assert r_stl.status == 200
        assert verify_stl_manifold_euler(stl_bytes).is_watertight_genus_zero is True

        conn.request("GET", "/api/export/relief.dxf?t_min=10&t_max=52")
        r_dxf = conn.getresponse()
        dxf_txt = r_dxf.read().decode("utf-8")
        assert r_dxf.status == 200
        assert verify_dxf_polyline_closure(dxf_txt).is_valid is True

        # Cross-origin CSRF attempt MUST return 403 Forbidden
        conn.request("GET", "/api/bootstrap", headers={"Origin": "https://attacker.example"})
        r_csrf = conn.getresponse()
        _ = r_csrf.read()
        assert r_csrf.status == 403

        conn.close()
    finally:
        set_kernel_network_seal(True)
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3.0)
    assert pathlib.Path(STATIC_DIR / "index.html").is_file()
