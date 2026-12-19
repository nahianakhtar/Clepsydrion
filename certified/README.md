# Clepsydrion, certified 12,519-zero edition

An independent second implementation of the Clepsydrion programme. It sits next to the v1.2 package in `src/clepsydrion` and does not change it. It uses its own import name, `clepsydrion_certified`, so the two packages can be installed side by side.

Author: Nahian Akhtar, Subvenyx Systems International.

## What it adds

| | v1.2 (`src/clepsydrion`) | this edition (`certified/`) |
| --- | --- | --- |
| Certified zeros | 205 (t <= 405.08) | 12,519 (10 < t <= 12,000) |
| Completeness check | Gram blocks with Trudgian's S(T) bound | Turing's method with Trudgian's constants: N(12000) <= 12,519.109, and 12,519 sign changes; Arb's count agrees |
| Lehmer pairs | Lehmer's pair at t = 7005 | all 667 CSV Lehmer pairs below t = 11,800 |
| External check | | reproduces the 48 Lehmer pairs Simonič reports among the first 1,000 zeros and Stopple's 29 among the first 649; every ordinate lies within 5.1e-11 of an Arb ball |
| Hypotheses | | three pre-registered tests, decided by thresholds fixed in code before the run |

### Cross-check between the two editions

The 200 zeros in `src/clepsydrion/static/startup_200_zeros.json` agree with this edition's table to within 5e-11. This edition also counts exactly 205 zeros up to t = 405.08, which matches the v1.2 certification. (`data/empirical_results.json` holds an older 125-zero run.)

## Results

| Hypothesis | Rule fixed before the run | Outcome |
| --- | --- | --- |
| H1 small-gap law | the count of normalized gaps below 0.1 lies in the 99% interval 5 to 24 around the Wigner-surmise expectation 13.426 (exact GUE: 13.620) and below the Poisson 0.5% quantile 1,103 | 8 observed, **survives** |
| H2 Lehmer containment | every CSV Lehmer pair has normalized gap below 0.25 | 547 of 667 exceed it, **falsified** |
| H3 envelope transfer | a constant fitted on x <= 1000.5 bounds the explicit-formula error on 1000.5 to 10000.5 | fitted 0.0135, held-out 0.0175, **falsified** |

The falsified results are reported as found. The value of the work is the protocol, not a claim about the Riemann Hypothesis beyond the range already verified.

## Correction in version 1.1.0

Version 1.0.0 built the C2 term of the Riemann-Siegel formula from the fourth derivative of Psi; Siegel's 1932 formula (eq. 45) uses the sixth. The kernel's error was up to 645 times Gabcke's proved bound (7.09e-7 at t = 10,000; 2.4e-10 after the fix). The zero table was not affected, because every ordinate is polished by an independent mpmath evaluation: a full rerun with the corrected kernel reproduced `results/zeros.txt` byte for byte and the three verdicts unchanged. The unit tests now check the kernel against Gabcke's bound instead of a heuristic tolerance. Version 1.0.0 also credited the zero count to Turing's method inside `mpmath.nzeros`, which at this height uses a stored list of exceptions to Rosser's rule; `turing.py` now proves the count directly.

## Tables and hashes

| File | SHA-256 of the file bytes |
| --- | --- |
| `results/zeros.txt` (as computed, printed from float64) | `24d8b75d61190196a61c184fae550c3cbba66575987b26943f4634f6082a9255` |
| `results/zeros_arb_10dp.txt` (correctly rounded from Arb balls; 37 lines differ by one unit in the tenth decimal) | `9a0da2a62ee7a9a451597173fb88f462993dba35904a47e7cd17b9d7d7fce5c0` |

The RFC 9162 Merkle root of the lines of `zeros_arb_10dp.txt` is `046d8f466b9f019e9466b2586c11578dbaa31455fd4c58410827f5c82aca56c2`; `merkle.inclusion_proof` gives a 14-hash proof for any row. Version 1.0.0 published `e2ee446f...` for `zeros.txt`, a hash of the text without its final newline; the file itself is unchanged.

## Layout

| Path | Contents |
| --- | --- |
| `src/clepsydrion_certified/` | Riemann-Siegel Z(t) with C0, C1, C2; zero enumeration and bracketed mpmath polishing; Turing's method (`turing.py`); RFC 9162 Merkle tree (`merkle.py`); SQLite result store (`store.py`); kernel check against Gabcke's bound (`differential.py`); exact psi(x) ledger; explicit formula; CSV Lehmer statistic; hypotheses |
| `tests/` | unit tests: Gabcke's bound, Siegel's C2, Merkle proofs, the SQLite store, Turing's bound at t = 600, mpmath reference values, exact integer ledgers and the Simonič count |
| `results/` | `zeros.txt`, `zeros_arb_10dp.txt`, `results.json`, `arb_report.json`, `bench.json`, `vectors.json` |
| `paper/` | journal paper, methods paper and Dual-Altitude article (PDF and LuaLaTeX source); `make_figs.py`; `vectors.py` recomputes every number quoted; `texmacros.py` writes the run-dependent numbers into `numbers.tex`; `bench.py` produces the timings |
| `app/` | desktop app: run `Clepsydrion.cmd` on Windows or `clepsydrion.sh` elsewhere (needs Python 3 and Edge, Chrome or Chromium) |
| `corpus/` | chronological SHA-256 manifest of the 12 primary sources, `harvest.py` to re-download them, `build_index.py` and `search.py` for the SQLite index (RRF, k = 60) |
| `verification/` | `arb_certify.py` (Arb enclosures and the correctly rounded table), four-viewport browser audit of the app, STL and DXF audit, OKLCH contrast gate, release gate report |

The 12 source PDFs and the SQLite index built from their text are not committed, because they are third-party works. `python corpus/harvest.py corpus/pdf` fetches them again, and `MANIFEST.sha256` verifies each file.

## Reproduce

```
cd certified
pip install -e ".[dev]"
clepsydrion-certified --tmax 12000 --out results
python -B verification/arb_certify.py results/zeros.txt
python -B paper/bench.py results
python -B paper/vectors.py results
python -B paper/texmacros.py results
pytest
ruff check src tests
mypy src tests
```

The full run refines every zero with mpmath and took 32 minutes of wall time (118 minutes of processor time) on 4 cores; Arb certifies the whole table in about 84 seconds on one core. Its checkpoints let an interrupted run resume.
