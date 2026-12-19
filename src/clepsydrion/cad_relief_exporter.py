"""
3D Critical-Strip Relief CAD Exporter (.STL Watertight Manifold & AutoCAD .DXF Closed Polylines).
Enforces exact Euler-Poincare polyhedral invariant V - E + F = 2 (genus g = 0, 0 boundary edges)
and closed-polyline flag verification per Subvenyx CAD release gates.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Sequence
from dataclasses import dataclass

from clepsydrion.guards import (
    install_zero_network_audithook,
    require_finite_float,
    require_positive_int,
)
from clepsydrion.zeta_kernel import critical_strip_relief_z

install_zero_network_audithook()


@dataclass(frozen=True)
class StlManifoldAudit:
    vertices: int
    edges: int
    faces: int
    euler_characteristic: int
    boundary_edges: int
    non_manifold_edges: int
    is_watertight_genus_zero: bool


@dataclass(frozen=True)
class DxfClosureAudit:
    total_polylines: int
    closed_polylines: int
    seqend_matches: bool
    has_eof_marker: bool
    is_valid: bool


def build_critical_strip_relief_grid(
    t_min: float = 10.0,
    t_max: float = 52.0,
    n_sigma: int = 25,
    n_t: int = 65,
    width_mm: float = 100.0,
    length_mm: float = 180.0,
    base_mm: float = 4.0,
    peak_relief_mm: float = 26.0,
) -> tuple[list[float], list[float], list[list[float]]]:
    """
    Generate calibrated physical millimeter relief z_mm[i][j] over sigma in [0, 1] x [t_min, t_max].
    Zero-locus wells of zeta(1/2 + i*t) rise as precision waveguide peaks along x = width_mm / 2.
    """
    ta = require_finite_float(t_min, "t_min")
    tb = require_finite_float(t_max, "t_max")
    rows = require_positive_int(n_sigma, "n_sigma", minimum=5)
    cols = require_positive_int(n_t, "n_t", minimum=5)
    w_mm = require_finite_float(width_mm, "width_mm")
    l_mm = require_finite_float(length_mm, "length_mm")
    b_mm = require_finite_float(base_mm, "base_mm")
    h_mm = require_finite_float(peak_relief_mm, "peak_relief_mm")
    if tb <= ta or w_mm <= 0.0 or l_mm <= 0.0 or b_mm <= 0.0 or h_mm <= 0.0:
        raise ValueError("Invalid physical CAD bounding box dimensions")

    sigmas = [i / float(rows - 1) for i in range(rows)]
    ts = [ta + (tb - ta) * j / float(cols - 1) for j in range(cols)]

    raw_grid: list[list[float]] = []
    r_min = float("inf")
    r_max = float("-inf")
    for sig in sigmas:
        row_vals: list[float] = []
        for tv in ts:
            val = critical_strip_relief_z(sig, tv, eps=1e-4, detrend_decay=True)
            row_vals.append(val)
            if val < r_min:
                r_min = val
            if val > r_max:
                r_max = val
        raw_grid.append(row_vals)

    span = max(r_max - r_min, 1e-9)
    z_mm: list[list[float]] = []
    for row_vals in raw_grid:
        z_mm.append([b_mm + h_mm * ((v - r_min) / span) for v in row_vals])

    x_mm = [s * w_mm for s in sigmas]
    y_mm = [((tv - ta) / (tb - ta)) * l_mm for tv in ts]
    return x_mm, y_mm, z_mm


def _triangle_normal(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    c: tuple[float, float, float],
) -> tuple[float, float, float]:
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    norm = math.sqrt(nx * nx + ny * ny + nz * nz)
    if norm < 1e-15:
        return (0.0, 0.0, 1.0)
    return (nx / norm, ny / norm, nz / norm)


def export_watertight_binary_stl(
    t_min: float = 10.0,
    t_max: float = 52.0,
    n_sigma: int = 25,
    n_t: int = 65,
) -> bytes:
    """
    Export a closed watertight genus-0 2-manifold binary .STL solid of the critical-strip relief.
    Vertex count V = 2*R*C, face count F = 4*R*C - 4, edge count E = 6*R*C - 6 => V - E + F = 2.
    """
    xs, ys, z_grid = build_critical_strip_relief_grid(t_min=t_min, t_max=t_max, n_sigma=n_sigma, n_t=n_t)
    rows = len(xs)
    cols = len(ys)

    # Quantize to float32 grid first so shared vertices match bit-for-bit in binary IEEE-754 float32 STL
    top_v: list[list[tuple[float, float, float]]] = []
    bot_v: list[list[tuple[float, float, float]]] = []
    for i in range(rows):
        t_row: list[tuple[float, float, float]] = []
        b_row: list[tuple[float, float, float]] = []
        xf = struct.unpack("<f", struct.pack("<f", xs[i]))[0]
        for j in range(cols):
            yf = struct.unpack("<f", struct.pack("<f", ys[j]))[0]
            zf = struct.unpack("<f", struct.pack("<f", z_grid[i][j]))[0]
            t_row.append((xf, yf, zf))
            b_row.append((xf, yf, 0.0))
        top_v.append(t_row)
        bot_v.append(b_row)

    tris: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = []

    # 1. Top surface (+z outward winding: (i,j) -> (i+1,j) -> (i+1,j+1) and (i,j) -> (i+1,j+1) -> (i,j+1))
    for i in range(rows - 1):
        for j in range(cols - 1):
            v00 = top_v[i][j]
            v10 = top_v[i + 1][j]
            v11 = top_v[i + 1][j + 1]
            v01 = top_v[i][j + 1]
            tris.append((v00, v10, v11))
            tris.append((v00, v11, v01))

    # 2. Bottom datum surface (-z outward winding: reverse of top!)
    for i in range(rows - 1):
        for j in range(cols - 1):
            b00 = bot_v[i][j]
            b10 = bot_v[i + 1][j]
            b11 = bot_v[i + 1][j + 1]
            b01 = bot_v[i][j + 1]
            tris.append((b00, b11, b10))
            tris.append((b00, b01, b11))

    # 3. Four perimeter side walls stitched with outward normals matching top/bottom half-edges:
    # South wall (j = 0, i: 0 -> R-1): reverses top edge (i,0)->(i+1,0)
    for i in range(rows - 1):
        tris.append((top_v[i + 1][0], top_v[i][0], bot_v[i][0]))
        tris.append((top_v[i + 1][0], bot_v[i][0], bot_v[i + 1][0]))

    # North wall (j = cols-1, i: 0 -> R-1): reverses top edge (i+1,C-1)->(i,C-1)
    c_last = cols - 1
    for i in range(rows - 1):
        tris.append((top_v[i][c_last], top_v[i + 1][c_last], bot_v[i + 1][c_last]))
        tris.append((top_v[i][c_last], bot_v[i + 1][c_last], bot_v[i][c_last]))

    # West wall (i = 0, j: 0 -> C-1): reverses top edge (0,j+1)->(0,j)
    for j in range(cols - 1):
        tris.append((top_v[0][j], top_v[0][j + 1], bot_v[0][j + 1]))
        tris.append((top_v[0][j], bot_v[0][j + 1], bot_v[0][j]))

    # East wall (i = rows-1, j: 0 -> C-1): reverses top edge (R-1,j)->(R-1,j+1)
    r_last = rows - 1
    for j in range(cols - 1):
        tris.append((top_v[r_last][j + 1], top_v[r_last][j], bot_v[r_last][j]))
        tris.append((top_v[r_last][j + 1], bot_v[r_last][j], bot_v[r_last][j + 1]))

    header = b"CLEPSYDRION CRITICAL STRIP RELIEF SOLID (SUBVENYX CAD G_BIT=1)".ljust(80, b" ")
    buf = bytearray(header)
    buf.extend(struct.pack("<I", len(tris)))
    for a, b, c in tris:
        nx, ny, nz = _triangle_normal(a, b, c)
        buf.extend(struct.pack("<12fH", nx, ny, nz, a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0))
    return bytes(buf)


def verify_stl_manifold_euler(stl_bytes: bytes) -> StlManifoldAudit:
    """
    Parse binary .STL bytes and verify closed orientable genus-0 2-manifold topology:
      - Every undirected edge appears in exactly 2 faces (0 boundary edges),
      - Every directed half-edge (u -> v) pairs with opposite (v -> u) (consistent outward normals),
      - Euler-Poincare characteristic V - E + F == 2.
    """
    if len(stl_bytes) < 84:
        raise ValueError("Binary STL shorter than 84-byte minimum header")
    (n_tris,) = struct.unpack("<I", stl_bytes[80:84])
    if len(stl_bytes) != 84 + 50 * n_tris:
        raise ValueError(f"STL byte length {len(stl_bytes)} != 84 + 50 * {n_tris}")

    vert_index: dict[tuple[float, float, float], int] = {}
    undirected_counts: dict[tuple[int, int], int] = {}
    directed_counts: dict[tuple[int, int], int] = {}

    offset = 84
    for _ in range(n_tris):
        vals = struct.unpack("<12fH", stl_bytes[offset : offset + 50])
        offset += 50
        pts = [
            (vals[3], vals[4], vals[5]),
            (vals[6], vals[7], vals[8]),
            (vals[9], vals[10], vals[11]),
        ]
        ids: list[int] = []
        for p in pts:
            vid = vert_index.get(p)
            if vid is None:
                vid = len(vert_index)
                vert_index[p] = vid
            ids.append(vid)

        for k in range(3):
            u = ids[k]
            v = ids[(k + 1) % 3]
            directed_counts[(u, v)] = directed_counts.get((u, v), 0) + 1
            ekey = (u, v) if u < v else (v, u)
            undirected_counts[ekey] = undirected_counts.get(ekey, 0) + 1

    v_cnt = len(vert_index)
    e_cnt = len(undirected_counts)
    f_cnt = n_tris
    euler = v_cnt - e_cnt + f_cnt

    boundary = sum(1 for c in undirected_counts.values() if c == 1)
    non_manifold = sum(1 for c in undirected_counts.values() if c != 2)
    orient_ok = all(cnt == 1 and directed_counts.get((v, u), 0) == 1 for (u, v), cnt in directed_counts.items())

    is_ok = (euler == 2) and (boundary == 0) and (non_manifold == 0) and orient_ok
    return StlManifoldAudit(
        vertices=v_cnt,
        edges=e_cnt,
        faces=f_cnt,
        euler_characteristic=euler,
        boundary_edges=boundary,
        non_manifold_edges=non_manifold,
        is_watertight_genus_zero=is_ok,
    )


def _dxf_closed_polyline(layer: str, points_xyz: Sequence[tuple[float, float, float]]) -> list[str]:
    """Emit an AutoCAD AC1009 closed 3D POLYLINE (flag 70 = 1 + 8 = 9, or 1 for 2D/3D closed loop)."""
    lines = [
        "0",
        "POLYLINE",
        "8",
        layer,
        "66",
        "1",
        "70",
        "9",
    ]
    for x, y, z in points_xyz:
        lines.extend(
            [
                "0",
                "VERTEX",
                "8",
                layer,
                "10",
                f"{x:.4f}",
                "20",
                f"{y:.4f}",
                "30",
                f"{z:.4f}",
                "70",
                "32",
            ]
        )
    lines.extend(["0", "SEQEND", "8", layer])
    return lines


def export_critical_strip_dxf(
    t_min: float = 10.0,
    t_max: float = 52.0,
    n_sigma: int = 21,
    n_t: int = 61,
    certified_gammas: Sequence[float] = (
        14.134725,
        21.022040,
        25.010858,
        30.424876,
        32.935062,
        37.586178,
        40.918719,
        43.327073,
        48.005151,
        49.773832,
    ),
) -> str:
    """
    Export stratified AutoCAD .DXF (AC1009 compatible) containing closed polyline frames,
    closed cross-sectional relief ribbons, closed critical-line waveguide loop, and
    16-gon zero-locus CAD markers around certified nontrivial zeros in [t_min, t_max].
    """
    xs, ys, z_grid = build_critical_strip_relief_grid(t_min=t_min, t_max=t_max, n_sigma=n_sigma, n_t=n_t)
    w_mm = xs[-1]
    l_mm = ys[-1]
    mid_idx = len(xs) // 2

    out: list[str] = [
        "0",
        "SECTION",
        "2",
        "HEADER",
        "9",
        "$ACADVER",
        "1",
        "AC1009",
        "0",
        "ENDSEC",
        "0",
        "SECTION",
        "2",
        "TABLES",
        "0",
        "TABLE",
        "2",
        "LAYER",
        "70",
        "4",
    ]
    for lname, color in (
        ("0_CHASSIS_FRAME", 8),
        ("1_CRITICAL_LINE_WAVEGUIDE", 2),
        ("2_RELIEF_CROSS_SECTIONS", 4),
        ("3_ZERO_LOCUS_NODES", 3),
    ):
        out.extend(["0", "LAYER", "2", lname, "70", "0", "62", str(color), "6", "CONTINUOUS"])
    out.extend(["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"])

    # 1. Closed outer chassis datum frame
    out.extend(
        _dxf_closed_polyline(
            "0_CHASSIS_FRAME",
            [(0.0, 0.0, 0.0), (w_mm, 0.0, 0.0), (w_mm, l_mm, 0.0), (0.0, l_mm, 0.0)],
        )
    )

    # 2. Closed vertical profile loop along the critical line sigma = 1/2 (top ridge + datum return)
    crit_loop = [(xs[mid_idx], ys[j], z_grid[mid_idx][j]) for j in range(len(ys))]
    crit_loop.extend([(xs[mid_idx], ys[-1], 0.0), (xs[mid_idx], ys[0], 0.0)])
    out.extend(_dxf_closed_polyline("1_CRITICAL_LINE_WAVEGUIDE", crit_loop))

    # 3. Closed cross-sectional relief slices across sigma in [0, 1]
    step_j = max(1, len(ys) // 12)
    for j in range(0, len(ys), step_j):
        slice_pts = [(xs[i], ys[j], z_grid[i][j]) for i in range(len(xs))]
        slice_pts.extend([(xs[-1], ys[j], 0.0), (xs[0], ys[j], 0.0)])
        out.extend(_dxf_closed_polyline("2_RELIEF_CROSS_SECTIONS", slice_pts))

    # 4. Closed 16-gon precision markers around each certified zero inside [t_min, t_max]
    radius_mm = 1.8
    for g in certified_gammas:
        gf = float(g)
        if t_min <= gf <= t_max:
            y_pos = ((gf - t_min) / (t_max - t_min)) * l_mm
            z_pos = critical_strip_relief_z(0.5, gf, eps=1e-4, detrend_decay=True)
            z_ring = min(30.0, max(4.5, 4.0 + 2.6 * z_pos))
            ring = [
                (
                    0.5 * w_mm + radius_mm * math.cos(2.0 * math.pi * k / 16.0),
                    y_pos + radius_mm * math.sin(2.0 * math.pi * k / 16.0),
                    z_ring,
                )
                for k in range(16)
            ]
            out.extend(_dxf_closed_polyline("3_ZERO_LOCUS_NODES", ring))

    out.extend(["0", "ENDSEC", "0", "EOF"])
    return "\n".join(out) + "\n"


def verify_dxf_polyline_closure(dxf_text: str) -> DxfClosureAudit:
    """Verify every POLYLINE entity in the DXF carries the closed bit (flag & 1 == 1) and a matching SEQEND."""
    tokens = [line.strip() for line in dxf_text.splitlines() if line.strip() != ""]
    pairs = [(tokens[i], tokens[i + 1]) for i in range(0, len(tokens) - 1, 2)]

    poly_cnt = 0
    closed_cnt = 0
    seqend_cnt = 0
    in_poly = False
    cur_flag = 0

    for code, val in pairs:
        if code == "0" and val == "POLYLINE":
            poly_cnt += 1
            in_poly = True
            cur_flag = 0
        elif in_poly and code == "70":
            cur_flag = int(val)
            if (cur_flag & 1) == 1:
                closed_cnt += 1
            in_poly = False
        elif code == "0" and val == "SEQEND":
            seqend_cnt += 1

    has_eof = len(pairs) > 0 and pairs[-1] == ("0", "EOF")
    ok = (poly_cnt > 0) and (poly_cnt == closed_cnt) and (poly_cnt == seqend_cnt) and has_eof
    return DxfClosureAudit(
        total_polylines=poly_cnt,
        closed_polylines=closed_cnt,
        seqend_matches=(poly_cnt == seqend_cnt),
        has_eof_marker=has_eof,
        is_valid=ok,
    )
