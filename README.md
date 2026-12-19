# Clepsydrion: Analytic, Spectral, and Polyhedral Metrology of the Riemann Critical Strip

**Author:** Nahian Akhtar (*Subvenyx Systems International*, New York City, USA)  
**License:** Apache License 2.0  
**Live Interactive 4D Cryo & Daylight Studio:** [https://subvenyx.com/notes/Clepsydrion.html](https://subvenyx.com/notes/Clepsydrion.html)

Clepsydrion is a zero-network Python 3.12 analytic number theory, random-matrix spectral statistics, de Bruijn-Newman heat-flow, and three-dimensional computer-aided design engine for quantitative verification of the Riemann zeta function across the critical strip $0 \le \mathrm{Re}(s) \le 1$.

## Certified 12,519-zero edition

[`certified/`](certified/README.md) holds an independent second implementation. It certifies 12,519 zeros up to t = 12,000, reproduces Simonič's published count of 48 Lehmer pairs among the first thousand zeros, and reports three pre-registered hypotheses (one survives, two are falsified). Its zeros agree with this package's 205-zero certification to within 5e-11.

## Key Verified Results

- **Turing-Trudgian Zero Certification:** Certifies the first $205$ critical-line zeros ($T \le 405.08$, $|\zeta(1/2 + i\gamma_n)| < 10^{-30}$) without perimeter contour integration using Illinois-Brent sign-change polishing on Hardy's real function $Z(t)$ and Trudgian's integrated $S(T)$ Gram-block bound.
- **Lehmer's 1956 Near-Collision Saddle ($t \approx 7005.08$):** Resolves $\gamma_{6709} = 7005.06286617$ and $\gamma_{6710} = 7005.10056467$ ($\Delta\gamma = 0.03769850$, `4.25%` of local mean spacing, intermediate peak $|Z(t_*)| = 0.003967$) in under $30\text{ ms}$ via a $33$-term Hardy-Littlewood approximate functional equation.
- **Calogero-Moser Heat Repulsion & GUE Dominance (`Conjecture H-1`):** Forward heat evolution to $\lambda = 0.20$ expands Lehmer's gap by $14.64\times$ to $0.55207724$ ($\lambda_{\mathrm{CSV}} = -0.00081718 < 0 \le \Lambda$); unfolded spacings yield Kolmogorov-Smirnov residual $D_{\mathrm{KS}}(\mathrm{GUE}) = 0.073417 < 0.50 \cdot D_{\mathrm{KS}}(\mathrm{Poisson}) = 0.176534$.
- **Weil-Guinand Prime Synthesis & Guth-Maynard $30/13$ Density:** Reconstructs Chebyshev's prime-power staircase $\psi(x)$ inside Schoenfeld's $\frac{1}{8\pi}\sqrt{x}\log^2 x$ envelope (peak ratio $0.887062 < 1.0$) and evaluates Guth and Maynard's $30/13$ zero-density exponent (`3.8462%` tighter than Huxley's $12/5$).
- **Watertight Genus-Zero CAD Reliefs:** Exports closed orientable binary `.STL` solids ($V = 3,250$, $E = 9,744$, $F = 6,496$, Euler characteristic $\chi = V - E + F = 2$, zero boundary edges) and $25/25$ closed-polyline AutoCAD `.DXF` contour toolpaths.
- **Zero-Metadata Dual Publications (August to December 2026 Audit):** Includes the six-page LuaLaTeX monograph (`paper/Clepsydrion_Riemann_Monograph.pdf`) and five-page feature essay (`article/Clepsydrion_Prime_Spectrum_Article.pdf`) covering primary literature from Riemann (1859) through Alpoge and Furman (`arXiv:2608.13637v2`), Schiller (`arXiv:2611.37492v1`), Ziheng, Terzopoulos, and Wu (`arXiv:2612.13303v2`), Liu (`arXiv:2612.21460v2`), Fan (`arXiv:2612.25550v1`), and Hardy (`arXiv:2612.26363v1`).

## Repository Layout

- `src/clepsydrion/guards.py`: IEEE-754 finite input guards and CPython `sys.addaudithook` outbound network block.
- `src/clepsydrion/zeta_kernel.py`: `mpmath`, Euler-Maclaurin, Gabcke-Siegel, and $33$-term approximate functional equation solvers for $\zeta(s)$, $\xi(s)$, $\vartheta(t)$, and $Z(t)$.
- `src/clepsydrion/turing_certifier.py`: Illinois-Brent root polisher, $28$-digit arbitrary-height polisher, Turing Gram-block certifier, and Lehmer pair analyzer.
- `src/clepsydrion/prime_explicit.py`: Chebyshev $\psi(x)$ sieve, truncated Weil-Guinand $\psi_K(x)$, Schoenfeld's RH tube, and Ingham / Huxley / Guth-Maynard zero-density curves.
- `src/clepsydrion/gue_spectral.py`: Riemann-von Mangoldt unfolding, closed-form Wigner GUE cumulative distribution, Kolmogorov-Smirnov statistics, and Montgomery pair correlation.
- `src/clepsydrion/heat_flow_lambda.py`: Jacobi-theta quadrature of $H_\lambda(z)$, Calogero-Moser ODE integrator, and `Conjecture H-1` verifier.
- `src/clepsydrion/cad_relief_exporter.py`: Watertight binary `.STL` ($V - E + F = 2$) and closed-polyline `.DXF` exporters.
- `src/clepsydrion/http_app.py` and `static/index.html`: Loopback (`127.0.0.1`) Origin-checked 4D Cryo Dark and Editorial Daylight CAD Observatory.

## Quickstart & Verification

```powershell
$env:PYTHONPATH = "src"
pytest -q
python -m clepsydrion.cli certify --zeros 105
python -m clepsydrion.cli lehmer
python -m clepsydrion.cli export-cad --stl exports/Clepsydrion_CriticalStrip_Relief.stl --dxf exports/Clepsydrion_CriticalStrip_Relief.dxf
python -m clepsydrion.cli serve --host 127.0.0.1 --port 8765
```
