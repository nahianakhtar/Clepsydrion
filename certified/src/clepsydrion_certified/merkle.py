"""Merkle tree hashing, inclusion proofs and consistency proofs as specified in RFC 9162, section 2.1.

MTH({}) = SHA-256(), MTH({d0}) = SHA-256(0x00 || d0), and for n > 1 with k the largest power of two
below n, MTH(D[n]) = SHA-256(0x01 || MTH(D[0:k]) || MTH(D[k:n])). An inclusion proof has at most
ceil(log2 n) hashes and a consistency proof at most ceil(log2 n) + 1, against n - 1 for a linear chain.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence


def _h(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def leaf_hash(d: bytes) -> bytes:
    return _h(b"\x00" + d)


def node_hash(left: bytes, right: bytes) -> bytes:
    return _h(b"\x01" + left + right)


def _split(n: int) -> int:
    k = 1
    while k << 1 < n:
        k <<= 1
    return k


def root(leaves: Sequence[bytes]) -> bytes:
    """MTH over the leaf data (not over pre-hashed leaves)."""
    level = [leaf_hash(d) for d in leaves]
    if not level:
        return _h(b"")
    return _root_of_hashes(level)


def _root_of_hashes(hs: Sequence[bytes]) -> bytes:
    if len(hs) == 1:
        return hs[0]
    k = _split(len(hs))
    return node_hash(_root_of_hashes(hs[:k]), _root_of_hashes(hs[k:]))


def inclusion_proof(index: int, leaves: Sequence[bytes]) -> list[bytes]:
    """PATH(m, D[n]) of RFC 9162 section 2.1.3.1."""
    if not 0 <= index < len(leaves):
        raise IndexError(index)
    return _path(index, [leaf_hash(d) for d in leaves])


def _path(m: int, hs: Sequence[bytes]) -> list[bytes]:
    if len(hs) == 1:
        return []
    k = _split(len(hs))
    if m < k:
        return [*_path(m, hs[:k]), _root_of_hashes(hs[k:])]
    return [*_path(m - k, hs[k:]), _root_of_hashes(hs[:k])]


def verify_inclusion(
    index: int, size: int, leaf: bytes, proof: Sequence[bytes], expected_root: bytes
) -> bool:
    """Verification algorithm of RFC 9162 section 2.1.3.2."""
    if not 0 <= index < size:
        return False
    fn, sn, r = index, size - 1, leaf_hash(leaf)
    for p in proof:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = node_hash(p, r)
            if not fn & 1:
                while fn and not fn & 1:
                    fn >>= 1
                    sn >>= 1
        else:
            r = node_hash(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == expected_root


def consistency_proof(m: int, leaves: Sequence[bytes]) -> list[bytes]:
    """PROOF(m, D[n]) of RFC 9162 section 2.1.4.1, for 0 < m <= n."""
    if not 0 < m <= len(leaves):
        raise ValueError("need 0 < m <= n")
    return _subproof(m, [leaf_hash(d) for d in leaves], True)


def _subproof(m: int, hs: Sequence[bytes], complete: bool) -> list[bytes]:
    n = len(hs)
    if m == n:
        return [] if complete else [_root_of_hashes(hs)]
    k = _split(n)
    if m <= k:
        return [*_subproof(m, hs[:k], complete), _root_of_hashes(hs[k:])]
    return [*_subproof(m - k, hs[k:], False), _root_of_hashes(hs[:k])]


def verify_consistency(m: int, n: int, old_root: bytes, new_root: bytes, proof: Sequence[bytes]) -> bool:
    """Verification algorithm of RFC 9162 section 2.1.4.2."""
    if not 0 < m <= n:
        return False
    if m == n:
        return not proof and old_root == new_root
    p = list(proof)
    if m & (m - 1) == 0:  # m is a power of two: the old root is the first node
        p.insert(0, old_root)
    if not p:
        return False
    fn, sn = m - 1, n - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = p[0]
    for c in p[1:]:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            fr = node_hash(c, fr)
            sr = node_hash(c, sr)
            if not fn & 1:
                while fn and not fn & 1:
                    fn >>= 1
                    sn >>= 1
        else:
            sr = node_hash(sr, c)
        fn >>= 1
        sn >>= 1
    return sn == 0 and fr == old_root and sr == new_root
