"""SQLite result store: one WAL database per run directory, written in a single transaction.

Rows are keyed by zero index n; the printed ordinate is kept as text (the archival form) and as REAL
(for range queries through an index). A run key, the SHA-256 of the kernel version and parameters,
lets a later run with identical inputs reuse the table instead of recomputing it.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Sequence
from pathlib import Path

from clepsydrion_certified import merkle

SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;
CREATE TABLE IF NOT EXISTS zero (n INTEGER PRIMARY KEY, gamma_text TEXT NOT NULL, gamma REAL NOT NULL);
CREATE INDEX IF NOT EXISTS zero_gamma ON zero (gamma);
CREATE TABLE IF NOT EXISTS run (key TEXT PRIMARY KEY, params TEXT NOT NULL, merkle_root TEXT NOT NULL,
                                rows INTEGER NOT NULL);
"""


def run_key(params: dict[str, object]) -> str:
    return hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()


def write(db: Path, params: dict[str, object], lines: Sequence[str]) -> str:
    """Store the zero table and its RFC 9162 Merkle root; returns the root as hex."""
    root = merkle.root([s.encode() for s in lines]).hex()
    with sqlite3.connect(db) as con:
        con.executescript(SCHEMA)
        con.execute("DELETE FROM zero")
        rows = ((i + 1, s, float(s)) for i, s in enumerate(lines))
        con.executemany("INSERT INTO zero VALUES (?, ?, ?)", rows)
        con.execute("INSERT OR REPLACE INTO run VALUES (?, ?, ?, ?)",
                    (run_key(params), json.dumps(params, sort_keys=True), root, len(lines)))
    return root


def cached(db: Path, params: dict[str, object]) -> list[str] | None:
    """Return the stored table when a run with identical parameters is recorded and its root still matches."""
    if not db.exists():
        return None
    with sqlite3.connect(db) as con:
        row = con.execute("SELECT merkle_root, rows FROM run WHERE key = ?", (run_key(params),)).fetchone()
        if row is None:
            return None
        lines = [r[0] for r in con.execute("SELECT gamma_text FROM zero ORDER BY n")]
    if len(lines) != row[1] or merkle.root([s.encode() for s in lines]).hex() != row[0]:
        return None
    return lines


def count_between(db: Path, lo: float, hi: float) -> int:
    with sqlite3.connect(db) as con:
        q = "SELECT COUNT(*) FROM zero WHERE gamma > ? AND gamma <= ?"
        return int(con.execute(q, (lo, hi)).fetchone()[0])
