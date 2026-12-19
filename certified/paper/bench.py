"""Timing measurements quoted in the methods paper. They describe one machine and are reported as such.
Usage, from certified/: python -B paper/bench.py results  (writes results/bench.json)
"""

from __future__ import annotations

import json
import os
import platform
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from clepsydrion_certified import merkle, store
from clepsydrion_certified.riemann_siegel import hardy_z


def best(fn, repeat: int = 5) -> float:  # type: ignore[no-untyped-def]
    out = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t0)
    return min(out)


def main(res: Path) -> None:
    lines = (res / "zeros.txt").read_text().split()
    tmp = Path(tempfile.mkdtemp())
    r: dict[str, object] = {
        "machine": f"{platform.processor() or platform.machine()}, {os.cpu_count()} cores",
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
    }
    # one transaction for the whole table (the store's path) against one commit per row
    r["store_write_one_transaction_s"] = best(lambda: store.write(tmp / "a.sqlite", {"k": 1}, lines), 3)

    def per_row(sync: str, journal: str) -> float:
        db = tmp / f"b_{sync}_{journal}.sqlite"
        db.unlink(missing_ok=True)
        con = sqlite3.connect(db, isolation_level=None)
        con.execute(f"PRAGMA journal_mode = {journal}")
        con.execute(f"PRAGMA synchronous = {sync}")
        con.execute("CREATE TABLE zero (n INTEGER PRIMARY KEY, gamma_text TEXT, gamma REAL)")
        t0 = time.perf_counter()
        for i, s in enumerate(lines):
            con.execute("BEGIN")
            con.execute("INSERT INTO zero VALUES (?, ?, ?)", (i + 1, s, float(s)))
            con.execute("COMMIT")
        dt = time.perf_counter() - t0
        con.close()
        return dt

    r["per_row_commit_wal_full_s"] = per_row("FULL", "WAL")
    r["per_row_commit_wal_normal_s"] = per_row("NORMAL", "WAL")
    # range count with and without the index on gamma
    db = tmp / "a.sqlite"
    con = sqlite3.connect(db)
    q = "SELECT COUNT(*) FROM zero WHERE gamma > ? AND gamma <= ?"
    with_index = best(lambda: [con.execute(q, (5000.0 + k, 5100.0 + k)).fetchone() for k in range(200)]) / 200
    con.execute("DROP INDEX zero_gamma")
    without = best(lambda: [con.execute(q, (5000.0 + k, 5100.0 + k)).fetchone() for k in range(200)]) / 200
    con.close()
    r["range_count_with_index_us"] = with_index * 1e6
    r["range_count_without_index_us"] = without * 1e6
    # Merkle tree over all rows, and one inclusion proof
    leaves = [s.encode() for s in lines]
    r["merkle_root_s"] = best(lambda: merkle.root(leaves), 3)
    proof = merkle.inclusion_proof(6708, leaves)
    r["inclusion_proof_hashes"] = len(proof)
    r["inclusion_proof_bytes"] = 32 * len(proof)
    r["chain_proof_bytes"] = 32 * (len(lines) - 1)
    # vectorised Z(t) against one call per point
    ts = np.linspace(1000.0, 1100.0, 20000)
    vec = best(lambda: hardy_z(ts), 3) / ts.size
    one = best(lambda: [hardy_z(float(t)) for t in ts[:2000]], 3) / 2000
    r["z_vectorised_us_per_point"] = vec * 1e6
    r["z_scalar_us_per_point"] = one * 1e6
    r["z_speedup"] = one / vec
    r["note"] = "minimum of repeated runs; single machine; not a benchmark of SQLite or numpy in general"
    (res / "bench.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
