"""Write app/data.js from a results directory: zero table, Lehmer pairs, verdicts, provenance,
the log10|zeta(sigma + it)| grid for the relief, and the C0, C1, C2 coefficient tables that the
browser kernel interpolates. Usage: python -B app/build_data.py results
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import mpmath
import numpy as np

from clepsydrion_certified import merkle
from clepsydrion_certified.riemann_siegel import _coefficient_splines

HERE = Path(__file__).resolve().parent


def grid() -> dict[str, object]:
    old = HERE / "data.js"
    if old.exists():
        t = old.read_text()
        g = json.loads(t[t.index("{") : t.rstrip().rstrip(";").rindex("}") + 1]).get("grid")
        if g:
            return dict(g)
    sig = [round(0.025 * i, 3) for i in range(41)]
    ts = [round(0.125 * j, 3) for j in range(801)]
    with mpmath.workdps(15):
        rows = [
            [round(float(mpmath.log10(abs(mpmath.zeta(mpmath.mpc(s, t))) + 1e-300)), 4) for s in sig]
            for t in ts
        ]
    return {"sigma": sig, "t": ts, "log10abs": rows}


def main(res_dir: str) -> None:
    res = Path(res_dir)
    report = json.loads((res / "results.json").read_text())
    table = res / "zeros_arb_10dp.txt"
    lines = (table if table.exists() else res / "zeros.txt").read_text().split()
    root = merkle.root([s.encode() for s in lines]).hex()
    file_hash = hashlib.sha256((table if table.exists() else res / "zeros.txt").read_bytes()).hexdigest()
    s0, s1, s2 = _coefficient_splines()
    p = np.linspace(0.0, 1.0, 1201)
    h2 = next(v for v in report["verdicts"] if v["name"] == "H2")
    pairs = [
        {k: (round(v, 6) if isinstance(v, float) else v) for k, v in q.items()} for q in h2["detail"]["pairs"]
    ]
    data = {
        "meta": {
            "version": report["version"],
            "zeros": report["zeros"],
            "t_max": report["t_max"],
            "zeros_sha256": file_hash,
            "merkle_root": root,
            "turing": report.get("turing"),
            "kernel_check": report.get("kernel_vs_mpmath_gabcke_ratio"),
            "corpus_chain_head": "69af0d13f249ce6f801088e73e0d17598403b7059010914e70a08c39d41b460d",
            "table": table.name if table.exists() else "zeros.txt",
        },
        "rs": {
            "n": 1201,
            "c0": [float(f"{x:.13g}") for x in s0(p)],
            "c1": [float(f"{x:.13g}") for x in s1(p)],
            "c2": [float(f"{x:.13g}") for x in s2(p)],
        },
        "grid": grid(),
        "zeros_text": lines,
        "lehmer": pairs,
        "verdicts": [
            {
                "name": v["name"],
                "status": v["status"],
                "detail": {k: w for k, w in v["detail"].items() if k != "pairs"},
            }
            for v in report["verdicts"]
        ],
    }
    (HERE / "data.js").write_text("window.CLEP_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
    print("data.js", (HERE / "data.js").stat().st_size, "bytes,", len(lines), "zeros")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results")
