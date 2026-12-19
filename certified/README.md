# Clepsydrion, certified 12,519-zero edition

An independent second implementation of the Clepsydrion programme. It sits next to the v1.2 package in `src/clepsydrion` and does not change it. It uses its own import name, `clepsydrion_certified`, so the two packages can be installed side by side.

Author: Nahian Akhtar, Subvenyx Systems International.

## What it adds

| | v1.2 (`src/clepsydrion`) | this edition (`certified/`) |
| --- | --- | --- |
| Certified zeros | 205 (t <= 405.08) | 12,519 (10 < t <= 12,000) |
| Completeness check | Gram blocks with Trudgian's S(T) bound | enumerated count equals Turing's-method N(T) exactly |
| Lehmer pairs | Lehmer's pair at t = 7005 | all 667 CSV Lehmer pairs below t = 11,800 |
| External check | | reproduces the 48 Lehmer pairs Simonič reports among the first 1,000 zeros |
| Hypotheses | | three pre-registered tests, decided by thresholds fixed in code before the run |

### Cross-check between the two editions

The 200 zeros in `src/clepsydrion/static/startup_200_zeros.json` agree with this edition's table to within 5e-11. This edition also counts exactly 205 zeros up to t = 405.08, which matches the v1.2 certification. (`data/empirical_results.json` holds an older 125-zero run.)

## Results

| Hypothesis | Rule fixed before the run | Outcome |
| --- | --- | --- |
| H1 small-gap law | the count of normalized gaps below 0.1 lies in the GUE 99% interval 5 to 24 and below the Poisson 0.5% quantile 1,103 | 8 observed, **survives** |
| H2 Lehmer containment | every CSV Lehmer pair has normalized gap below 0.25 | 547 of 667 exceed it, **falsified** |
| H3 envelope transfer | a constant fitted on x <= 1000.5 bounds the explicit-formula error on 1000.5 to 10000.5 | fitted 0.0135, held-out 0.0175, **falsified** |

The falsified results are reported as found. The value of the work is the protocol, not a claim about the Riemann Hypothesis beyond the range already verified.

Zero table SHA-256: `e2ee446f2af14fb06f2882b2c778d96d596e4fa7d97af2117dee05cc0c0bb2dd`.

## Layout

| Path | Contents |
| --- | --- |
| `src/clepsydrion_certified/` | Riemann-Siegel Z(t) with C0, C1, C2; zero enumeration with completeness check and bracketed mpmath polishing; exact psi(x) ledger; explicit formula; CSV Lehmer statistic; hypotheses |
| `tests/` | 36 tests, including mpmath reference values, exact integer ledgers and the Simonič count |
| `results/` | `zeros.txt` (12,519 ordinates, 10 decimals) and `results.json` |
| `paper/` | journal paper and Dual-Altitude article (PDF and LuaLaTeX source), `make_figs.py` |
| `app/` | desktop app: run `Clepsydrion.cmd` on Windows or `clepsydrion.sh` elsewhere (needs Python 3 and Edge, Chrome or Chromium) |
| `corpus/` | chronological SHA-256 manifest of the 12 primary sources, `harvest.py` to re-download them, `build_index.py` and `search.py` for the SQLite index (RRF, k = 60) |
| `verification/` | browser verification of the app, STL and DXF audit, release gate report |

The 12 source PDFs and the SQLite index built from their text are not committed, because they are third-party works. `python corpus/harvest.py corpus/pdf` fetches them again, and `MANIFEST.sha256` verifies each file.

## Reproduce

```
cd certified
pip install -e ".[dev]"
clepsydrion-certified --tmax 12000 --out results
pytest
ruff check src tests
mypy src tests
```

The full run refines every zero with mpmath and takes about 30 minutes on 4 cores. Its checkpoints let an interrupted run resume.
