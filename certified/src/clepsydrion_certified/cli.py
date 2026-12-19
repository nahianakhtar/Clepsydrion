"""Command line: enumerate zeros, run H1-H3, write JSON and the zero table."""

from __future__ import annotations

import argparse
import json
import math
import pathlib
from dataclasses import asdict

import numpy as np

from clepsydrion_certified import __version__, store
from clepsydrion_certified.differential import gabcke_ratios
from clepsydrion_certified.hypothesis import evaluate_h1, evaluate_h2, evaluate_h3
from clepsydrion_certified.turing import turing_upper_bound, zeros_above
from clepsydrion_certified.zeros import ZeroSet, find_zeros, polish


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="clepsydrion-certified")
    ap.add_argument("--tmax", type=float, default=12000.0)
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    ap.add_argument("--no-polish", action="store_true")
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    zs: ZeroSet = find_zeros(args.tmax)
    if not zs.complete:
        raise SystemExit(f"incomplete: {zs.gammas.size} of {zs.certified_count}")
    if not args.no_polish:
        zs = polish(zs, cache_dir=args.out / ".polish_cache")
    np.savetxt(args.out / "zeros.txt", zs.gammas, fmt="%.10f")
    lines = (args.out / "zeros.txt").read_text().split()
    params = {"kernel": __version__, "t_max": args.tmax, "polish": not args.no_polish}
    root = store.write(args.out / "clepsydrion.sqlite", params, lines)
    h = 20.0
    bound = turing_upper_bound(args.tmax, h, zeros_above(args.tmax, h))
    turing = {"method": "Trudgian 2011 Thm 2.2, a = 2.067, b = 0.059", "window": h, "upper_bound": bound,
              "sign_changes": int(zs.gammas.size), "proved": math.floor(bound) == int(zs.gammas.size)}
    verdicts = [evaluate_h1(zs.gammas), evaluate_h2(zs.gammas, args.tmax), evaluate_h3(zs.gammas)]
    report = {
        "version": __version__,
        "t_max": args.tmax,
        "zeros": int(zs.gammas.size),
        "certified_count": zs.certified_count,
        "zeros_sha256": zs.sha256(),
        "zeros_merkle_root_rfc9162": root,
        "turing": turing,
        "kernel_vs_mpmath_gabcke_ratio": gabcke_ratios(t_max=args.tmax),
        "verdicts": [asdict(v) for v in verdicts],
    }
    (args.out / "results.json").write_text(json.dumps(report, indent=1))
    for v in verdicts:
        print(v.name, v.status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
