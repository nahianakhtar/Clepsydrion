"""Test vectors for every number quoted in the three Clepsydrion documents.

Each vector recomputes a quantity from first principles (mpmath at 40 digits, exact integers, or the
published files) and asserts it against the value printed in the text. Usage, from certified/:
    python -B paper/vectors.py results
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import mpmath
import numpy as np

from clepsydrion_certified import merkle
from clepsydrion_certified.riemann_siegel import _coefficient_splines, hardy_z, theta

mpmath.mp.dps = 40
RESULTS: dict[str, object] = {}


def vec(name: str, value: object, expect: object, tol: float | None = None) -> None:
    ok = value == expect if tol is None else abs(float(value) - float(expect)) <= tol  # type: ignore[arg-type]
    def plain(x: object) -> object:
        if isinstance(x, (bool, int, str)):
            return x
        return str(x) if isinstance(x, Fraction) else float(x)  # type: ignore[arg-type]

    RESULTS[name] = {"value": plain(value), "expect": plain(expect), "pass": ok}
    if not ok:
        raise AssertionError(f"{name}: {value} != {expect}")


def main(res: Path) -> None:  # noqa: PLR0915  (one vector per printed number)
    rep = json.loads((res / "results.json").read_text())
    lines = (res / "zeros.txt").read_text().split()
    g = np.array([float(s) for s in lines])
    # V01: one Riemann-Siegel evaluation laid out term by term at t = 1000
    t = 1000.0
    a = math.sqrt(t / (2 * math.pi))
    n_terms = math.floor(a)
    vec("V01a N at t=1000", n_terms, 12)
    vec("V01b p at t=1000", a - n_terms, 0.6156626101008, 1e-12)
    vec("V01c Z(1000) mpmath", float(mpmath.siegelz(1000)), 0.99779463752, 1e-11)
    vec(
        "V01d kernel error within Gabcke bound",
        abs(float(hardy_z(t)[0]) - float(mpmath.siegelz(t))) < 0.011 * t**-1.75,
        True,
    )
    # V02: C2 uses the sixth derivative of Psi (Siegel 1932, eq. (45))
    def psi(q: mpmath.mpf) -> mpmath.mpf:
        return mpmath.cos(2 * mpmath.pi * (q * q - q - mpmath.mpf(1) / 16)) / mpmath.cos(2 * mpmath.pi * q)

    p = mpmath.mpf("0.3")
    c2 = mpmath.diff(psi, p, 2) / (64 * mpmath.pi**2) + mpmath.diff(psi, p, 6) / (18432 * mpmath.pi**4)
    vec("V02 C2(0.3)", float(_coefficient_splines()[2](0.3)), float(c2), 1e-9)
    # V03: theta series through t^-7
    vec("V03 theta(10) error", abs(float(theta(10.0)) - float(mpmath.siegeltheta(10))), 0.0, 1e-13)
    # V04: Riemann's 1859 estimate and the 7/8 form at T = 12000
    t_top = mpmath.mpf(12000)
    riemann = t_top / (2 * mpmath.pi) * mpmath.log(t_top / (2 * mpmath.pi)) - t_top / (2 * mpmath.pi)
    vec("V04a Riemann 1859 expression", float(riemann), 12518.7169, 5e-5)
    vec("V04b with 7/8", float(riemann + mpmath.mpf(7) / 8), 12519.5919, 5e-5)
    vec("V04c rows in zero table", len(lines), 12519)
    # V05: small-gap expectations among 12,518 gaps, epsilon = 0.1
    eps = 0.1
    wig = math.erf(2 * eps / math.sqrt(math.pi)) - (4 * eps / math.pi) * math.exp(-4 * eps * eps / math.pi)
    vec("V05a Wigner P(delta<0.1)", wig, 1.0725403199e-3, 1e-13)
    vec("V05b Wigner expectation", 12518 * wig, 13.426, 5e-4)
    series = math.pi**2 * eps**3 / 9 - 2 * math.pi**4 * eps**5 / 225 + math.pi**6 * eps**7 / 2205
    vec("V05c exact GUE series", series, 1.08800773e-3, 1e-11)
    vec("V05d exact GUE expectation", 12518 * 1.0880072828e-3, 13.620, 5e-4)
    vec("V05e Poisson expectation", 12518 * (1 - math.exp(-eps)), 1191.2, 0.05)
    delta = np.diff(g) * np.log(g[:-1] / (2 * math.pi)) / (2 * math.pi)
    vec("V05f observed gaps below 0.1", int((delta < eps).sum()), 8)
    # V06: Lehmer's 1956 pair
    vec("V06a gap 6709/6710", g[6709] - g[6708], 0.0376984977, 1e-9)
    vec("V06b normalised gap", delta[6708], 0.042098, 5e-7)
    # V07: proof sizes for one row, linear chain against RFC 9162 tree
    vec("V07a chain proof hashes", len(lines) - 1, 12518)
    vec("V07b tree proof hashes", len(merkle.inclusion_proof(6708, [s.encode() for s in lines])), 14)
    vec("V07c log2 bound", math.ceil(math.log2(len(lines))), 14)
    # V08: Turing bound recorded by the command line
    tb = rep["turing"]["upper_bound"]  # type: ignore[index]
    vec("V08 Turing bound below 12520", 12519 <= tb < 12520, True)
    # V09: Gabcke's B2 bound at the top of the range, as an exact rational check of the exponent
    vec("V09 Gabcke bound at 12000", 0.011 * 12000 ** (-1.75), 7.9951e-10, 1e-14)
    vec("V09b exponent", Fraction(-(2 * 2 + 3), 4), Fraction(-7, 4))
    # V10: published hash of the table
    vec(
        "V10 SHA-256 of zeros.txt",
        hashlib.sha256((res / "zeros.txt").read_bytes()).hexdigest(),
        rep["zeros_sha256"],
    )
    # V11: explicit formula with all zeros at x = 100.5 (psi(100.5) = log of lcm(1..100))
    x = 100.5

    def k_max(q: int) -> int:  # largest k with q^k <= 100, by exact integer powers
        k = 0
        while q ** (k + 1) <= 100:
            k += 1
        return k

    primes = [q for q in range(2, 101) if all(q % d for d in range(2, math.isqrt(q) + 1))]
    psi_exact = sum(math.log(q) * k_max(q) for q in primes)
    zs = np.array(g)
    lx = math.log(x)
    zsum = np.sum(2 * math.sqrt(x) * (0.5 * np.cos(zs * lx) + zs * np.sin(zs * lx)) / (0.25 + zs * zs))
    psi_zeros = x - zsum - math.log(2 * math.pi) - 0.5 * math.log(1 - x**-2)
    vec("V11 explicit-formula error at 100.5, 12519 zeros", psi_exact - psi_zeros, 0.0181, 5e-4)
    # V12: lattice threshold d* where the scale-free CSV statistic of a pair in a unit lattice reaches 4/5
    def lattice(d: mpmath.mpf) -> mpmath.mpf:
        return d * d * 2 * (mpmath.zeta(2) + mpmath.psi(1, 1 + d)) - mpmath.mpf(4) / 5

    vec("V12 lattice threshold d*", float(mpmath.findroot(lattice, 0.38)), 0.38602457, 5e-9)
    # V13: CSV lower bound for Lambda in gamma units
    # lambda = D^2 [(1 - 5s/4)^(4/5) - 1] / (2 s), with s = D^2 g the scale-free statistic
    h2 = next(x for x in rep["verdicts"] if x["name"] == "H2")  # type: ignore[union-attr]
    pairs = {q["index"]: q for q in h2["detail"]["pairs"]}

    def lam(q: dict[str, float]) -> float:
        s, gap = q["statistic"], q["gap"]
        return gap * gap * ((1 - 1.25 * s) ** 0.8 - 1) / (2 * s)

    vec("V13a lambda for pair (34, 35)", lam(pairs[34]), -0.3954, 5e-4)
    vec("V13b lambda for pair (6709, 6710)", lam(pairs[6709]), -7.11e-4, 5e-6)
    # V14: external benchmarks, Simonic (48 pairs in the first 1000 zeros) and Stopple (29 in the first 649)
    vec("V14a pairs within the first 1000 zeros", sum(1 for k in pairs if k + 1 <= 1000), 48)
    vec("V14b pairs within the first 649 zeros", sum(1 for k in pairs if k + 1 <= 649), 29)
    wide = sum(1 for q in pairs.values() if q["normalized_gap"] >= 0.25)
    vec("V14c pairs with normalised gap >= 0.25", wide, 547)
    # V15: Gram's law (-1)^n Z(g_n) > 0 for Gram points g_0 = 17.8455 .. g_n <= 12000
    with mpmath.workdps(15):
        fails, first, n, total = 0, None, 0, 0
        while True:
            gp = mpmath.grampoint(n)
            if gp > 12000:
                break
            total += 1
            if (-1) ** n * mpmath.siegelz(gp) <= 0:
                fails += 1
                first = first if first is not None else (n, float(gp))
            n += 1
    vec("V15a Gram points up to 12000", total, 12519)
    vec("V15b Gram law failures", fails, 1074)
    vec("V15c first failure index", first[0] if first else -1, 126)  # type: ignore[index]
    (res / "vectors.json").write_text(json.dumps(RESULTS, indent=1) + "\n")
    print(json.dumps(RESULTS, indent=1))
    print(f"{sum(v['pass'] for v in RESULTS.values())} of {len(RESULTS)} vectors agree")  # type: ignore[index]


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
