"""Build chronological SHA-256 manifest and SQLite WAL hybrid index (FTS5 BM25 + TF-IDF cosine, fused by RRF k=60)."""
import json, hashlib, sqlite3, sys, pathlib, re, math, collections
from pypdf import PdfReader
root = pathlib.Path(sys.argv[1]); pdfdir = root / "pdf"
log = [r for r in json.load(open(pdfdir / "_fetch_log.json")) if r["ok"]]
log.sort(key=lambda r: (r["year"], r["file"]))
db = root / "clepsydrion_corpus.sqlite"
if db.exists(): db.unlink()
con = sqlite3.connect(db); con.execute("PRAGMA journal_mode=WAL")
con.executescript("""
CREATE TABLE doc(id INTEGER PRIMARY KEY, file TEXT, year TEXT, authors TEXT, title TEXT, doi TEXT, tier TEXT, sha256 TEXT, pages INT);
CREATE TABLE chunk(id INTEGER PRIMARY KEY, doc_id INT, page INT, text TEXT);
CREATE VIRTUAL TABLE chunk_fts USING fts5(text, content='chunk', content_rowid='id', tokenize='porter unicode61');
CREATE TABLE tfidf(chunk_id INT, term TEXT, w REAL);
CREATE INDEX tfidf_term ON tfidf(term);
""")
prev = "0" * 64; manifest = []
for i, r in enumerate(log, 1):
    p = pdfdir / r["file"]; b = p.read_bytes(); h = hashlib.sha256(b).hexdigest()
    assert h == r["sha256"], r["file"]
    rd = PdfReader(p); pages = [(pg.extract_text() or "") for pg in rd.pages]
    first = re.sub(r"\s+", " ", pages[0])[:400]
    chain = hashlib.sha256((prev + h).encode()).hexdigest(); prev = chain
    con.execute("INSERT INTO doc VALUES(?,?,?,?,?,?,?,?,?)", (i, r["file"], r["year"], r["authors"], r["title"], r["doi"], r["tier"], h, len(pages)))
    for n, t in enumerate(pages, 1):
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) > 40:
            con.execute("INSERT INTO chunk(doc_id,page,text) VALUES(?,?,?)", (i, n, t))
    manifest.append({**{k: r[k] for k in ("year","authors","title","doi","url","tier","fetched_utc","bytes")}, "file": r["file"], "sha256": h, "chain_sha256": chain, "pages": len(pages), "first_page_excerpt": first[:160]})
con.execute("INSERT INTO chunk_fts(chunk_fts) VALUES('rebuild')")
# TF-IDF table (second ranker)
tok = lambda s: re.findall(r"[a-z][a-z0-9]{2,}", s.lower())
rows = con.execute("SELECT id,text FROM chunk").fetchall(); N = len(rows)
df = collections.Counter(); tfs = {}
for cid, t in rows:
    c = collections.Counter(tok(t)); tfs[cid] = c; df.update(c.keys())
for cid, c in tfs.items():
    ws = {w: (1 + math.log(n)) * math.log(N / df[w]) for w, n in c.items()}
    norm = math.sqrt(sum(v * v for v in ws.values())) or 1.0
    con.executemany("INSERT INTO tfidf VALUES(?,?,?)", [(cid, w, v / norm) for w, v in ws.items()])
con.execute("CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT)")
sys.path.insert(0, str(root.parent / "src"))
from clepsydrion_certified import merkle  # noqa: E402
tree_root = merkle.root([bytes.fromhex(m["sha256"]) for m in manifest]).hex()
con.executemany("INSERT INTO meta VALUES(?,?)", [("chain_head", prev), ("merkle_root_rfc9162", tree_root), ("rrf_k", "60"), ("chunks", str(N)), ("docs", str(len(log)))])
con.commit(); con.close()
json.dump({"ordering": "chronological by publication year",
           "hash_chain": "chain_i = SHA256(chain_{i-1} || sha256_i), chain_0 = 0^64; a linear chain, not a Merkle tree",
           "chain_head": prev, "merkle_head": prev,
           "merkle_tree": "RFC 9162 section 2.1 tree hash over the raw 32-byte SHA-256 digests in document order",
           "merkle_root_rfc9162": tree_root, "documents": manifest}, open(root / "MANIFEST.json", "w"), indent=1)
with open(root / "MANIFEST.sha256", "w") as f:
    for m in manifest: f.write(f"{m['sha256']}  pdf/{m['file']}\n")
print("docs", len(log), "chunks", N, "head", prev[:16])
for m in manifest: print(m["file"], "|", m["first_page_excerpt"][:110])
