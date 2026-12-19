"""Hybrid search: BM25 (FTS5) and TF-IDF cosine rankings fused with Reciprocal Rank Fusion, k=60."""
import sqlite3, sys, re
def rrf_search(db: str, q: str, k: int = 60, top: int = 5):
    con = sqlite3.connect(db)
    terms = re.findall(r"[a-z][a-z0-9]{2,}", q.lower())
    fts = " OR ".join(terms)
    bm = [r[0] for r in con.execute("SELECT rowid FROM chunk_fts WHERE chunk_fts MATCH ? ORDER BY bm25(chunk_fts) LIMIT 50", (fts,))]
    ph = ",".join("?" * len(terms))
    tf = [r[0] for r in con.execute(f"SELECT chunk_id FROM tfidf WHERE term IN ({ph}) GROUP BY chunk_id ORDER BY SUM(w) DESC LIMIT 50", terms)]
    score: dict[int, float] = {}
    for lst in (bm, tf):
        for rank, cid in enumerate(lst, 1):
            score[cid] = score.get(cid, 0.0) + 1.0 / (k + rank)
    best = sorted(score.items(), key=lambda x: -x[1])[:top]
    out = []
    for cid, s in best:
        f, pg, t = con.execute("SELECT d.file, c.page, c.text FROM chunk c JOIN doc d ON d.id=c.doc_id WHERE c.id=?", (cid,)).fetchone()
        out.append((round(s, 5), f, pg, t[:140]))
    return out
if __name__ == "__main__":
    for row in rrf_search(sys.argv[1], " ".join(sys.argv[2:])): print(row)
