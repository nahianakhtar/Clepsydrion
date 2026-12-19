"""Certified enumeration of zeta zeros 1/2 + i gamma with 10 < gamma <= T.

Sign changes of Z on a uniform grid are refined by Brent's method. The count is compared
with mpmath.nzeros(T), which at these heights relies on tables of exceptions to Rosser's
rule rather than on Turing's method; turing.py supplies the independent Turing bound
that the command line records. Cells where |Z| has a sharp local minimum without a sign change are
subdivided, so close pairs (Lehmer pairs) narrower than the grid are recovered.
"""

from __future__ import annotations

import hashlib
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import mpmath
import numpy as np
import numpy.typing as npt
from scipy.optimize import brentq

from clepsydrion_certified.riemann_siegel import hardy_z

FloatArray = npt.NDArray[np.float64]


@dataclass(frozen=True)
class ZeroSet:
    gammas: FloatArray
    t_max: float
    certified_count: int

    @property
    def complete(self) -> bool:
        return int(self.gammas.size) == self.certified_count

    def sha256(self) -> str:
        """SHA-256 of zeros.txt as written: one '%.10f' line per zero, each ending in a newline."""
        text = "".join(f"{g:.10f}\n" for g in self.gammas)
        return hashlib.sha256(text.encode()).hexdigest()


def _zf(x: float) -> float:
    return float(hardy_z(x)[0])


def _refine_cell(a: float, b: float, depth: int = 0) -> list[float]:
    """Return zeros inside [a, b] where Z(a), Z(b) share a sign but |Z| dips (possible close pair)."""
    xs = np.linspace(a, b, 41)
    zs = hardy_z(xs)
    roots: list[float] = []
    sc = np.nonzero(np.sign(zs[:-1]) != np.sign(zs[1:]))[0]
    for i in sc:
        roots.append(float(brentq(_zf, xs[i], xs[i + 1], xtol=1e-13)))
    if not roots and depth < 4:
        k = int(np.argmin(np.abs(zs)))
        lo, hi = xs[max(k - 1, 0)], xs[min(k + 1, 40)]
        return _refine_cell(lo, hi, depth + 1)
    return roots


def find_zeros(t_max: float, step: float = 0.01, t_min: float = 10.0) -> ZeroSet:
    grid = np.arange(t_min, t_max + step, step)
    z = hardy_z(grid)
    sgn = np.sign(z)
    idx = np.nonzero(sgn[:-1] != sgn[1:])[0]
    roots = [float(brentq(_zf, grid[i], grid[i + 1], xtol=1e-13)) for i in idx]
    certified = int(mpmath.nzeros(t_max))
    if len(roots) != certified:
        absz = np.abs(z)
        dip = (absz[1:-1] < absz[:-2]) & (absz[1:-1] < absz[2:]) & (sgn[:-2] == sgn[2:])
        local_min = np.nonzero(dip)[0] + 1
        # rank dips by depth relative to the local scale and inspect the sharpest
        score = absz[local_min] / (np.abs(z[local_min - 1]) + np.abs(z[local_min + 1]) + 1e-300)
        for j in local_min[np.argsort(score)][: 4 * (certified - len(roots)) + 20]:
            extra = _refine_cell(float(grid[j - 1]), float(grid[j + 1]))
            if len(extra) >= 2:
                roots.extend(extra)
            if len(roots) >= certified:
                break
    roots_arr = np.unique(np.round(np.array(sorted(roots)), 12))
    return ZeroSet(gammas=roots_arr, t_max=t_max, certified_count=certified)


def bracket_halfwidth(t: float) -> float:
    """Refinement bracket half-width: Riemann-Siegel error budget 0.05 a^{-7/2}, floor 2e-4."""
    a = math.sqrt(t / (2 * math.pi))
    return float(max(2e-4, 0.05 * a**-3.5))


def _polish_one(g: float) -> float:
    """Bracketed Illinois refinement; the bracket widens up to 4x, and no sign change raises."""
    h = bracket_halfwidth(g)
    with mpmath.workdps(22):
        for scale in (1, 2, 4):
            lo, hi = mpmath.mpf(g) - h * scale, mpmath.mpf(g) + h * scale
            if mpmath.siegelz(lo) * mpmath.siegelz(hi) < 0:
                r = mpmath.findroot(mpmath.siegelz, (lo, hi), solver="illinois", tol=mpmath.mpf("1e-28"))
                return float(r)
    raise RuntimeError(f"no sign change within 4 bracket widths of {g}")


def polish(zs: ZeroSet, workers: int = 4, cache_dir: Path | None = None, chunk: int = 1000) -> ZeroSet:
    """Refine every float64 zero with mpmath.siegelz inside a sign-change bracket, in parallel.

    With `cache_dir`, each block of `chunk` refined ordinates is checkpointed as a .npy file and reused,
    so an interrupted run resumes where it stopped. Post-conditions: ordinates remain strictly increasing
    and no ordinate moves beyond four bracket half-widths.
    """
    parts: list[FloatArray] = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for lo in range(0, zs.gammas.size, chunk):
            seg = zs.gammas[lo : lo + chunk]
            path = cache_dir / f"polish_{lo:06d}_{seg.size}.npy" if cache_dir is not None else None
            if path is not None and path.exists():
                cached = np.load(path)
                lim = np.array([4 * bracket_halfwidth(x) for x in seg])
                # Reuse a block when every cached ordinate lies inside the bracket of its float64 root.
                # A block identical to its input would be unpolished, so at least one value must differ.
                # With an accurate kernel some float64 roots equal their polished values, which is allowed.
                within = bool(np.all(np.abs(cached - seg) <= lim)) and bool(np.any(cached != seg))
                if cached.size == seg.size and within:
                    parts.append(cached)
                    continue
            done = np.array(list(ex.map(_polish_one, seg.tolist(), chunksize=32)))
            if path is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                np.save(path, done)
            parts.append(done)
    out = np.concatenate(parts)
    lim_all = np.array([4 * bracket_halfwidth(x) for x in zs.gammas])
    if np.any(np.diff(out) <= 0) or bool(np.any(np.abs(out - zs.gammas) > lim_all)):
        raise RuntimeError("polish moved a zero outside its bracket")
    return ZeroSet(gammas=out, t_max=zs.t_max, certified_count=zs.certified_count)


def normalized_gaps(gammas: FloatArray) -> FloatArray:
    """delta_n = (gamma_{n+1} - gamma_n) * log(gamma_n / 2 pi) / (2 pi); mean spacing 1 asymptotically."""
    g = np.asarray(gammas, dtype=np.float64)
    return np.diff(g) * np.log(g[:-1] / (2 * math.pi)) / (2 * math.pi)


def riemann_von_mangoldt(t: float) -> float:
    """Smooth main term of N(T): theta(T)/pi + 1."""
    return float(mpmath.siegeltheta(t) / mpmath.pi + 1)
