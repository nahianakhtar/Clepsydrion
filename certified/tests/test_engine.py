from __future__ import annotations

import hashlib
from pathlib import Path

import mpmath
import numpy as np
import pytest

from clepsydrion_certified import merkle, store
from clepsydrion_certified.turing import turing_upper_bound

LEAVES = [f"{k:04d}".encode() for k in range(23)]


def test_empty_and_single_roots() -> None:
    assert merkle.root([]) == hashlib.sha256(b"").digest()
    assert merkle.root([b"a"]) == hashlib.sha256(b"\x00a").digest()


def test_three_leaf_shape() -> None:
    a, b, c = (merkle.leaf_hash(x) for x in (b"a", b"b", b"c"))
    assert merkle.root([b"a", b"b", b"c"]) == merkle.node_hash(merkle.node_hash(a, b), c)


@pytest.mark.parametrize("n", [1, 2, 3, 5, 8, 12, 23])
def test_every_inclusion_proof_verifies(n: int) -> None:
    leaves = LEAVES[:n]
    r = merkle.root(leaves)
    for i in range(n):
        p = merkle.inclusion_proof(i, leaves)
        assert len(p) <= max(0, (n - 1).bit_length())
        assert merkle.verify_inclusion(i, n, leaves[i], p, r)
        assert not merkle.verify_inclusion(i, n, leaves[i] + b"x", p, r)


@pytest.mark.parametrize("n", [2, 3, 7, 8, 12, 23])
def test_every_consistency_proof_verifies(n: int) -> None:
    leaves = LEAVES[:n]
    new = merkle.root(leaves)
    for m in range(1, n):
        old = merkle.root(leaves[:m])
        p = merkle.consistency_proof(m, leaves)
        assert len(p) <= (n - 1).bit_length() + 1
        assert merkle.verify_consistency(m, n, old, new, p)
        assert not merkle.verify_consistency(m, n, merkle.leaf_hash(b"forged"), new, p)


def test_store_round_trip_and_cache(tmp_path: Path) -> None:
    db = tmp_path / "run.sqlite"
    lines = ["14.1347251417", "21.0220396388", "25.0108575801"]
    params = {"t_max": 30.0, "kernel": "test"}
    root = store.write(db, params, lines)
    assert root == merkle.root([s.encode() for s in lines]).hex()
    assert store.cached(db, params) == lines
    assert store.cached(db, {"t_max": 31.0, "kernel": "test"}) is None
    assert store.count_between(db, 20.0, 30.0) == 2


def test_turing_bound_proves_first_zeros() -> None:
    # N(600) = 341; zeros 342..380 (mpmath.zetazero) play the role of the zeros found above t0 = 600.
    above = np.array([float(mpmath.zetazero(k).imag) for k in range(342, 381)])
    assert above[0] > 600.0
    bound = turing_upper_bound(600.0, 20.0, above)
    assert 341 <= bound < 342
    # dropping a zero above t0 can only weaken the bound, never make it wrong
    assert turing_upper_bound(600.0, 20.0, above[1:]) >= bound
