"""Phase 5 release gates. G_bit = 1 only if every gate passes.

G1 zero-dash      no U+2012..U+2015 in prose deliverables (tex, md, html, js, extracted PDF text)
G2 codepoints     no Bidi controls, tag characters, variation selectors, zero-width or no-break spaces, emoji
G3 lexicon        no Kobak excess-vocabulary words in prose
G4 metadata       PDFs carry no Info dictionary entries and no XMP stream; images carry no text chunks
G5 opsec          no e-mail addresses, home paths, user names, tokens or session URLs in any text file
G6 burstiness     sentence-length coefficient of variation >= 0.45 for paper and article prose
G7 contrast       every app text pair has WCAG ratio >= 7.0 and APCA |Lc| >= 75
G8 provenance     corpus SHA-256 values and hash chain recompute to the manifest head
G9 build          pytest, ruff, mypy logs report success; STL/DXF verification passed
"""
from __future__ import annotations
import hashlib, json, pathlib, re, statistics, sys, zlib
from pypdf import PdfReader

ROOT = pathlib.Path(sys.argv[1])
TEXT_EXT = {".tex", ".md", ".html", ".js", ".py", ".txt", ".json", ".csv", ".cmd", ".sh", ".toml", ".dxf", ".log"}
PROSE_EXT = {".tex", ".md", ".html"}
DASH = re.compile("[\u2012\u2013\u2014\u2015]")
BAD_CP = re.compile("[\u00A0\u2007\u202F\u200B-\u200F\u2028-\u202E\u2060-\u2069\uFEFF\uFE00-\uFE0F\U000E0000-\U000E007F\U000E0100-\U000E01EF\U0001F000-\U0001FAFF\u2600-\u27BF]")
KOBAK = ["delve", "delves", "delving", "underscore", "underscores", "underscored", "showcase", "showcases", "showcasing",
         "pivotal", "realm", "tapestry", "seamless", "seamlessly", "meticulous", "meticulously", "intricate",
         "multifaceted", "commendable", "noteworthy", "invaluable", "unparalleled", "testament", "groundbreaking"]
# patterns are assembled from fragments so that this file does not match its own scan
_J = "".join
OPSEC = [re.compile(p, re.I) for p in [r"[\w.+-]+@[\w-]+\.[\w.]+", _J(["/ro", "ot/"]), _J(["/ho", "me/us", "er"]), _J(["C:", r"\\", "Users"]),
                                       _J(["clau", r"de\.ai/co", "de"]), _J(["sess", "ion_[0-9A-Za-z]{10,}"]), r"gh[pousr]_[A-Za-z0-9]{20,}",
                                       r"sk-[A-Za-z0-9]{20,}", _J(["/tm", "p/cla", "ude"])]]
OPSEC_ALLOW = {"OFL_SpaceGrotesk.txt"}

def files(exts):
    return [p for p in ROOT.rglob("*") if p.is_file() and p.suffix.lower() in exts and "fonts" not in p.parts]

def pdf_text(p):
    return "\n".join((pg.extract_text() or "") for pg in PdfReader(p).pages)

report: dict[str, dict] = {}
def gate(name, ok, detail): report[name] = {"pass": bool(ok), "detail": detail}

pdfs = sorted(p for p in ROOT.rglob("*.pdf") if "Clepsydrion_Riemann_Corpus" not in str(p))
own_texts = {str(p.relative_to(ROOT)): p.read_text(errors="replace") for p in files(TEXT_EXT) if "Clepsydrion_Riemann_Corpus" not in str(p)}
pdf_texts = {str(p.relative_to(ROOT)): pdf_text(p) for p in pdfs}

hits = {k: len(DASH.findall(v)) for k, v in {**{k: v for k, v in own_texts.items() if pathlib.Path(k).suffix in PROSE_EXT}, **pdf_texts}.items()}
gate("G1_zero_dash", sum(hits.values()) == 0, {k: v for k, v in hits.items() if v})

cp = {k: sorted({f"U+{ord(c):04X}" for c in BAD_CP.findall(v)}) for k, v in {**own_texts, **pdf_texts}.items()}
gate("G2_codepoints", not any(cp.values()), {k: v for k, v in cp.items() if v})

lex = {}
for k, v in {**{k: v for k, v in own_texts.items() if pathlib.Path(k).suffix in PROSE_EXT}, **pdf_texts}.items():
    found = sorted({w for w in KOBAK if re.search(rf"\b{w}\b", v, re.I)})
    if found: lex[k] = found
gate("G3_lexicon", not lex, lex)

meta = {}
for p in pdfs:
    r = PdfReader(p); info = r.trailer.get("/Info"); info = dict(info.get_object()) if info is not None else {}
    xmp = "/Metadata" in r.trailer["/Root"]
    if info or xmp: meta[str(p.relative_to(ROOT))] = {"info": {str(a): str(b) for a, b in info.items()}, "xmp": xmp}
for p in ROOT.rglob("*.png"):
    b = p.read_bytes(); chunks = []; i = 8
    while i < len(b):
        n = int.from_bytes(b[i:i+4], "big"); t = b[i+4:i+8].decode("latin1"); chunks.append(t); i += 12 + n
    bad = [c for c in chunks if c in ("tEXt", "zTXt", "iTXt", "eXIf", "tIME")]
    if bad: meta[str(p.relative_to(ROOT))] = bad
gate("G4_zero_metadata", not meta, meta)

op = {}
for k, v in {**own_texts, **pdf_texts}.items():
    if pathlib.Path(k).name in OPSEC_ALLOW: continue
    f = sorted({m.group(0) for rx in OPSEC for m in rx.finditer(v)})
    if f: op[k] = f[:5]
gate("G5_opsec", not op, op)

def cv_of(text):
    text = re.sub(r"\\begin\{(equation|thebibliography|table|tabular|figure)\}.*?\\end\{\1\}", " ", text, flags=re.S)
    text = re.sub(r"\$[^$]*\$", "X", text); text = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", text); text = re.sub(r"[{}]", " ", text)
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) >= 3]
    L = [len(s.split()) for s in sents]
    return round(statistics.pstdev(L) / statistics.mean(L), 3), len(L)
bur = {k: cv_of(v) for k, v in own_texts.items() if k.endswith(("paper.tex", "article.tex", "README.md"))}
gate("G6_burstiness", bool(bur) and all(c >= 0.45 for c, _ in bur.values()), bur)

def lin(c):
    c /= 255; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def rgb(h): return [int(h[i:i+2], 16) for i in (1, 3, 5)]
def wcag(fg, bg):
    L = lambda h: 0.2126*lin(rgb(h)[0]) + 0.7152*lin(rgb(h)[1]) + 0.0722*lin(rgb(h)[2])
    a, b = sorted([L(fg), L(bg)], reverse=True); return (a + 0.05) / (b + 0.05)
def apca(fg, bg):
    Y = lambda h: sum(k * (v / 255) ** 2.4 for k, v in zip((0.2126729, 0.7151522, 0.0721750), rgb(h)))
    clamp = lambda y: y if y > 0.022 else y + (0.022 - y) ** 1.414
    yt, yb = clamp(Y(fg)), clamp(Y(bg))
    if yb > yt: s = (yb ** 0.56 - yt ** 0.57) * 1.14; s = 0 if s < 0.1 else s - 0.027
    else: s = (yb ** 0.65 - yt ** 0.62) * 1.14; s = 0 if s > -0.1 else s + 0.027
    return s * 100
# every text colour used in the app; brand hues #38D4F2 and #D4A14B are graphics-only (curves, relief, pins, rules)
pairs = [("ink", "#E6EEF5", "#0B1017"), ("ink", "#E6EEF5", "#101924"), ("ink-2", "#C3D2DF", "#0B1017"), ("ink-2", "#C3D2DF", "#101924"),
         ("cryo-text", "#60DDF5", "#0B1017"), ("cryo-text", "#60DDF5", "#101924"), ("gilt-text", "#E7CA9A", "#0B1017"),
         ("gilt-text", "#E7CA9A", "#101924"), ("button", "#0B1017", "#60DDF5")]
graphics_only = {"#38D4F2", "#D4A14B"}
css = next(ROOT.rglob("Clepsydrion/index.html")).read_text()
text_rules = re.findall(r"(?<![-\w])color:\s*var\(--(cryo|gilt)\)", css)
con = {f"{n} on {b}": {"wcag": round(wcag(f, b), 2), "apca_Lc": round(apca(f, b), 1)} for n, f, b in pairs}
con["brand_hue_used_as_css_text_colour"] = len(text_rules)
gate("G7_contrast", all(v["wcag"] >= 7.0 and abs(v["apca_Lc"]) >= 75 for k, v in con.items() if isinstance(v, dict)) and not text_rules, con)

corp = next(ROOT.rglob("Clepsydrion_Riemann_Corpus/MANIFEST.json"))
m = json.load(open(corp)); prev = "0" * 64; bad = []
for d in m["documents"]:
    h = hashlib.sha256((corp.parent / "pdf" / d["file"]).read_bytes()).hexdigest()
    if h != d["sha256"]: bad.append(d["file"])
    prev = hashlib.sha256((prev + h).encode()).hexdigest()
gate("G8_provenance", not bad and prev == m["merkle_head"] and len(m["documents"]) >= 12, {"docs": len(m["documents"]), "head": prev, "mismatch": bad})

logs = {p.name: p.read_text() for p in ROOT.rglob("*.log")}
ok9 = (re.search(r"\d+ passed", logs.get("pytest.log", "")) and "failed" not in logs.get("pytest.log", "") and "error" not in logs.get("pytest.log", "").lower()
       and "All checks passed" in logs.get("ruff.log", "") and "Success" in logs.get("mypy.log", "") and '"pass": true' in logs.get("browser_verify.log", ""))
gate("G9_build", ok9, {k: v.strip().splitlines()[-1][:120] if v.strip() else "" for k, v in logs.items()})

g_bit = int(all(v["pass"] for v in report.values()))
out = {"G_bit": g_bit, "gates": report}
(ROOT / "GATE_REPORT.json").write_text(json.dumps(out, indent=1, ensure_ascii=True))
for k, v in report.items(): print(("PASS " if v["pass"] else "FAIL ") + k, "" if v["pass"] else json.dumps(v["detail"])[:400])
print("G_bit =", g_bit)
