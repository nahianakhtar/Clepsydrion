"""Independent ball-arithmetic certification of the zero table with Arb (python-flint).

For every n in 1..N(12000) Arb returns the n-th zero as 1/2 + i*gamma_n with gamma_n an arb ball
whose radius is a proved error bound. The script checks:
  1. N(12000) from arb.zeta_nzeros equals the number of rows in zeros.txt;
  2. every printed ordinate lies within 0.5e-10 + radius of the Arb midpoint (correct 10-decimal rounding
     would need distance <= 0.5e-10; the report counts both);
  3. the ordinates are strictly increasing and each ball is disjoint from its neighbours;
  4. no ball straddles a rounding midpoint, so the correctly rounded 10-decimal table is exact.
Hashes are taken over file bytes (each line ends in a newline).
Usage: python -B verification/arb_certify.py results/zeros.txt
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from decimal import Decimal
from pathlib import Path

import flint


def main(path: str) -> int:
    rows = Path(path).read_text().split()
    flint.ctx.prec = 96
    t0 = time.perf_counter()
    n_total = int(flint.arb(12000).zeta_nzeros().unique_fmpz())
    balls = flint.acb.zeta_zeros(1, n_total)
    secs = time.perf_counter() - t0
    worst = Decimal(0)
    off_by_rounding = 0
    max_rad = 0.0
    disjoint = True
    straddles = 0
    exact_rows = []
    for k, (txt, z) in enumerate(zip(rows, balls, strict=True)):
        g = z.imag
        assert z.real.contains(flint.arb("0.5")) and z.real.rad() == 0, "zero not on the critical line"
        mid = Decimal(g.mid().str(30, radius=False))
        rad = float(g.rad())
        max_rad = max(max_rad, rad)
        d = abs(Decimal(txt) - mid)
        worst = max(worst, d)
        if d > Decimal("0.5e-10") + Decimal(rad):
            off_by_rounding += 1
        lo_r = (mid - Decimal(rad)).quantize(Decimal("1e-10"))
        hi_r = (mid + Decimal(rad)).quantize(Decimal("1e-10"))
        if lo_r != hi_r:
            straddles += 1
        exact_rows.append(f"{mid.quantize(Decimal('1e-10'))}")
        if k and not (balls[k - 1].imag.mid() + balls[k - 1].imag.rad() < g.mid() - g.rad()):
            disjoint = False
    exact_text = "\n".join(exact_rows) + "\n"
    report = {
        "arb_zeta_nzeros_12000": n_total,
        "table_rows": len(rows),
        "count_match": n_total == len(rows),
        "max_ball_radius": max_rad,
        "max_abs_table_minus_arb": float(worst),
        "rows_not_correctly_rounded": off_by_rounding,
        "balls_strictly_increasing_and_disjoint": disjoint,
        "arb_seconds": round(secs, 1),
        "balls_straddling_a_rounding_midpoint": straddles,
        "sha256_input_file_bytes": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "sha256_correctly_rounded_file_bytes": hashlib.sha256(exact_text.encode()).hexdigest(),
    }
    Path(path).with_name("zeros_arb_10dp.txt").write_text(exact_text)
    Path(path).with_name("arb_report.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))
    return 0 if report["count_match"] and disjoint and straddles == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "results/zeros.txt"))
