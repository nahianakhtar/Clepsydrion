"""Vector figures for the Clepsydrion paper (Latin Modern via LuaLaTeX-compatible PDF)."""
import json, math, pathlib, sys
import numpy as np, matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
from scipy.special import erf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from clepsydrion_certified.riemann_siegel import hardy_z
from clepsydrion_certified.zeros import normalized_gaps
from clepsydrion_certified.explicit import psi_explicit, truncation_envelope
from clepsydrion_certified.primes import psi_table

BASE = pathlib.Path(__file__).resolve().parents[1]
R = BASE / "results"; F = BASE / "paper/fig"
g = np.loadtxt(R / "zeros.txt"); res = json.load(open(R / "results.json"))
TEAL, GOLD, INK, GREY = "#0E6E86", "#9A6A12", "#111820", "#5A6875"
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 9, "axes.edgecolor": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "pdf.fonttype": 42,
                     "figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False})
meta = {"Creator": None, "Producer": None, "CreationDate": None}

d = normalized_gaps(g)
fig, ax = plt.subplots(figsize=(6.2, 2.6))
ax.hist(d, bins=np.linspace(0, 3.2, 65), density=True, color="#B9D7E0", edgecolor="#FFFFFF", lw=0.4, label=f"zeta, {d.size} gaps")
s = np.linspace(0, 3.2, 400)
ax.plot(s, 32 / math.pi**2 * s**2 * np.exp(-4 * s**2 / math.pi), color=TEAL, lw=1.6, label="GUE Wigner surmise")
ax.plot(s, np.exp(-s), color=GOLD, lw=1.4, ls="--", label="Poisson")
ax.set_xlabel(r"normalized gap $\delta_n$"); ax.set_ylabel("density"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(F / "gaps.pdf", metadata=meta); plt.close(fig)

t = np.linspace(7004.6, 7005.6, 3000); z = hardy_z(t)
fig, ax = plt.subplots(figsize=(6.2, 2.3))
ax.axhline(0, color=GREY, lw=0.6); ax.plot(t, z, color=TEAL, lw=1.4)
sel = (g > t[0]) & (g < t[-1]); ax.plot(g[sel], 0 * g[sel], "o", color=GOLD, ms=4)
ax.set_xlabel(r"$t$"); ax.set_ylabel(r"$Z(t)$")
ins = ax.inset_axes([0.62, 0.52, 0.34, 0.42]); tt = np.linspace(7005.04, 7005.12, 800)
ins.plot(tt, hardy_z(tt), color=TEAL, lw=1.2); ins.axhline(0, color=GREY, lw=0.5)
ins.plot(g[6708:6710], [0, 0], "o", color=GOLD, ms=3.5); ins.tick_params(labelsize=6)
ins.ticklabel_format(useOffset=False, style="plain"); ins.set_xticks([7005.05, 7005.08, 7005.11])
fig.tight_layout(); fig.savefig(F / "lehmer.pdf", metadata=meta); plt.close(fig)

xs = np.arange(10.5, 10000.6, 1.0); tab = psi_table(10001)
err = np.abs(tab[np.floor(xs).astype(int)] - psi_explicit(xs, g)); env = truncation_envelope(xs, float(g[-1]))
h3 = [v for v in res["verdicts"] if v["name"] == "H3"][0]["detail"]
fig, ax = plt.subplots(figsize=(6.2, 2.5))
ax.semilogx(xs, err / env, color=TEAL, lw=0.5)
ax.axhline(h3["C_fit"], color=GOLD, lw=1.2, ls="--", label=r"$C_{\mathrm{fit}}$ from $x\leq 1000.5$")
ax.axvline(1000.5, color=INK, lw=0.9, ls=":")
ax.set_xlabel(r"$x$"); ax.set_ylabel(r"$|\psi(x)-\psi_T(x)|\,/\,B(x)$"); ax.legend(frameon=False, loc="upper left")
fig.tight_layout(); fig.savefig(F / "explicit.pdf", metadata=meta); plt.close(fig)
# kernel error before and after the C2 correction, against Gabcke's bounds (Borwein, Bradley, Crandall 2000, p. 260)
import mpmath  # noqa: E402
from scipy.interpolate import CubicSpline  # noqa: E402

from clepsydrion_certified.riemann_siegel import _psi, theta  # noqa: E402

with mpmath.workdps(40):
    grid = np.linspace(0.0, 1.0, 1201)
    c2_old = []
    for x in grid:
        q = mpmath.mpf(x) + (mpmath.mpf("1e-25") if abs(x - 0.25) < 1e-12 or abs(x - 0.75) < 1e-12 else 0)
        c2_old.append(float(mpmath.diff(_psi, q, 2) / (64 * mpmath.pi**2) + mpmath.diff(_psi, q, 4) / (18432 * mpmath.pi**4)))
s2_old = CubicSpline(grid, np.array(c2_old))
from clepsydrion_certified.riemann_siegel import _coefficient_splines  # noqa: E402

s0, s1, s2 = _coefficient_splines()
ts = np.geomspace(200, 12000, 70)
ref = np.array([float(mpmath.siegelz(x)) for x in ts])
def z_with(c2spl, x):
    a = math.sqrt(x / (2 * math.pi)); n = math.floor(a); p = a - n; th = float(theta(x))
    main = 2 * sum(math.cos(th - x * math.log(k)) / math.sqrt(k) for k in range(1, n + 1))
    return main + (1 if n % 2 else -1) * a ** -0.5 * (s0(p) + s1(p) / a + c2spl(p) / a**2)
old = np.abs(np.array([z_with(s2_old, x) for x in ts]) - ref)
new = np.abs(np.array([z_with(s2, x) for x in ts]) - ref)
fig, ax = plt.subplots(figsize=(6.2, 2.6))
ax.loglog(ts, old, "o", color=GOLD, ms=3, label=r"$C_2$ with $\Psi^{(4)}$ (released version)")
ax.loglog(ts, new, "s", color=TEAL, ms=3, label=r"$C_2$ with $\Psi^{(6)}$ (corrected)")
ax.loglog(ts, 0.011 * ts ** -1.75, color=INK, lw=1.0, label=r"Gabcke bound $0.011\,t^{-7/4}$")
ax.loglog(ts, 0.053 * ts ** -1.25, color=GREY, lw=0.9, ls="--", label=r"Gabcke bound $0.053\,t^{-5/4}$ (after $C_1$)")
ax.set_xlabel(r"$t$"); ax.set_ylabel(r"$|Z_{\mathrm{kernel}}(t)-Z(t)|$"); ax.legend(frameon=False, fontsize=7, loc="lower left")
fig.tight_layout(); fig.savefig(F / "kernel.pdf", metadata=meta); plt.close(fig)
print("max ratio old", float(np.max(old / (0.011 * ts ** -1.75))), "new", float(np.max(new / (0.011 * ts ** -1.75))))
print("figs ok")
