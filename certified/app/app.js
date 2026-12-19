"use strict";
/* Clepsydrion desktop client. All data comes from data.js (window.CLEP_DATA), written by build_data.py. */
const D = window.CLEP_DATA;
const $ = (id) => document.getElementById(id);
const ZT = D.zeros_text;
const Z = Float64Array.from(ZT, Number);
const NZ = Z.length;
const TWO_PI = 2 * Math.PI;
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");

/* ---------- colour: OKLCH to sRGB (Ottosson 2020) for canvas drawing ---------- */
function oklchRgb(L, C, h) {
  const a = C * Math.cos(h * Math.PI / 180), b = C * Math.sin(h * Math.PI / 180);
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3,
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3;
  const lin = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
  return lin.map((v) => Math.round(255 * Math.max(0, Math.min(1, v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055))));
}
const css = (rgb, a = 1) => `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${a})`;
let P = {};
function isLight() {
  const forced = document.documentElement.dataset.theme;
  return forced === "light" || (forced !== "dark" && matchMedia("(prefers-color-scheme: light)").matches);
}
function palette() {
  const light = isLight();
  P = light ? {
    bg: oklchRgb(1, 0, 0), line: oklchRgb(0.86, 0.006, 256), text: oklchRgb(0.20, 0.018, 256), text2: oklchRgb(0.34, 0.018, 256),
    accent: oklchRgb(0.56, 0.15, 240), gold: oklchRgb(0.70, 0.14, 70), low: oklchRgb(0.93, 0.01, 256), mid: oklchRgb(0.80, 0.05, 230),
  } : {
    bg: oklchRgb(0.215, 0.014, 256), line: oklchRgb(0.34, 0.016, 256), text: oklchRgb(0.965, 0.004, 256), text2: oklchRgb(0.86, 0.01, 256),
    accent: oklchRgb(0.80, 0.12, 222), gold: oklchRgb(0.83, 0.12, 82), low: oklchRgb(0.25, 0.02, 256), mid: oklchRgb(0.45, 0.07, 230),
  };
}
const mix = (a, b, t) => a.map((v, k) => Math.round(v + (b[k] - v) * t));

/* ---------- SHA-256 and RFC 9162 Merkle tree (synchronous, works from file:// too) ---------- */
const K256 = new Uint32Array([0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6,
  0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147,
  0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1,
  0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
  0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
  0xc67178f2]);
function sha256(bytes) {
  const n = bytes.length, len = ((n + 9 + 63) >> 6) << 6, m = new Uint8Array(len);
  m.set(bytes); m[n] = 0x80; const dv = new DataView(m.buffer);
  dv.setUint32(len - 4, (n * 8) >>> 0); dv.setUint32(len - 8, Math.floor(n / 0x20000000));
  const H = new Uint32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
  const W = new Uint32Array(64), rotr = (x, r) => (x >>> r) | (x << (32 - r));
  for (let o = 0; o < len; o += 64) {
    for (let i = 0; i < 16; i++) W[i] = dv.getUint32(o + 4 * i);
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(W[i - 15], 7) ^ rotr(W[i - 15], 18) ^ (W[i - 15] >>> 3), s1 = rotr(W[i - 2], 17) ^ rotr(W[i - 2], 19) ^ (W[i - 2] >>> 10);
      W[i] = (W[i - 16] + s0 + W[i - 7] + s1) >>> 0;
    }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) {
      const t1 = (h + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K256[i] + W[i]) >>> 0;
      const t2 = ((rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) >>> 0;
      h = g; g = f; f = e; e = (d + t1) >>> 0; d = c; c = b; b = a; a = (t1 + t2) >>> 0;
    }
    H[0] += a; H[1] += b; H[2] += c; H[3] += d; H[4] += e; H[5] += f; H[6] += g; H[7] += h;
  }
  const out = new Uint8Array(32), ov = new DataView(out.buffer); H.forEach((v, i) => ov.setUint32(4 * i, v)); return out;
}
const enc = new TextEncoder();
const hex = (b) => Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
const cat = (...parts) => { const o = new Uint8Array(parts.reduce((s, p) => s + p.length, 0)); let k = 0; for (const p of parts) { o.set(p, k); k += p.length; } return o; };
const leafHash = (d) => sha256(cat(Uint8Array.of(0), d));
const nodeHash = (l, r) => sha256(cat(Uint8Array.of(1), l, r));
const split = (n) => { let k = 1; while (k * 2 < n) k *= 2; return k; };
let LEAVES = null;
function leaves() { if (!LEAVES) LEAVES = ZT.map((s) => leafHash(enc.encode(s))); return LEAVES; }
function mth(lo, hi) { if (hi - lo === 1) return leaves()[lo]; const k = split(hi - lo); return nodeHash(mth(lo, lo + k), mth(lo + k, hi)); }
function path(m, lo, hi) {
  if (hi - lo === 1) return [];
  const k = split(hi - lo);
  return m < k ? [...path(m, lo, lo + k), mth(lo + k, hi)] : [...path(m - k, lo + k, hi), mth(lo, lo + k)];
}
function verifyInclusion(index, size, leaf, proof, root) {
  let fn = index, sn = size - 1, r = leafHash(leaf);
  for (const p of proof) {
    if (sn === 0) return false;
    if (fn & 1 || fn === sn) { r = nodeHash(p, r); if (!(fn & 1)) while (fn && !(fn & 1)) { fn >>= 1; sn >>= 1; } } else r = nodeHash(r, p);
    fn >>= 1; sn >>= 1;
  }
  return sn === 0 && hex(r) === root;
}
let ROOT = null;
const merkleRoot = () => (ROOT ??= hex(mth(0, NZ)));

/* ---------- Riemann-Siegel kernel: theta through t^-7, C0, C1, C2 from the Python tables ---------- */
function theta(t) { return 0.5 * t * Math.log(t / TWO_PI) - 0.5 * t - Math.PI / 8 + 1 / (48 * t) + 7 / (5760 * t ** 3) + 31 / (80640 * t ** 5) + 381 / (1290240 * t ** 7); }
function coef(tab, p) {
  const n = D.rs.n - 1, x = p * n, i = Math.min(n - 1, Math.max(0, Math.floor(x))), u = x - i;
  const y = (k) => tab[Math.max(0, Math.min(n, k))];
  const y0 = y(i - 1), y1 = y(i), y2 = y(i + 1), y3 = y(i + 2);
  return y1 + 0.5 * u * (y2 - y0 + u * (2 * y0 - 5 * y1 + 4 * y2 - y3 + u * (3 * (y1 - y2) + y3 - y0)));
}
function hardyZ(t) {
  const a = Math.sqrt(t / TWO_PI), N = Math.floor(a), p = a - N, th = theta(t);
  let s = 0; for (let n = 1; n <= N; n++) s += Math.cos(th - t * Math.log(n)) / Math.sqrt(n);
  const r = coef(D.rs.c0, p) + coef(D.rs.c1, p) / a + coef(D.rs.c2, p) / (a * a);
  return 2 * s + (N % 2 ? 1 : -1) * r / Math.sqrt(a);
}
const gap = (i) => (i + 1 < NZ ? (Z[i + 1] - Z[i]) * Math.log(Z[i] / TWO_PI) / TWO_PI : NaN);
const LP = new Set(); D.lehmer.forEach((p) => { LP.add(p.index); LP.add(p.index + 1); });
const fmt = (x, d = 0) => x.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });

/* ---------- canvases ---------- */
function fit(cv) { const r = cv.getBoundingClientRect(), d = devicePixelRatio || 1; cv.width = Math.max(1, Math.round(r.width * d)); cv.height = Math.max(1, Math.round(r.height * d)); return d; }
function axisFont(d) { return `${12 * d}px ui-monospace, "Clep Mono", Menlo, monospace`; }

function drawSpark() {
  const cv = $("spark"), x = cv.getContext("2d"), d = fit(cv), W = cv.width, H = cv.height, a = 10, b = 60, n = 600;
  x.fillStyle = css(P.bg); x.fillRect(0, 0, W, H);
  x.strokeStyle = css(P.line); x.lineWidth = d; x.beginPath(); x.moveTo(0, H / 2); x.lineTo(W, H / 2); x.stroke();
  x.strokeStyle = css(P.accent); x.lineWidth = 1.6 * d; x.beginPath();
  for (let i = 0; i <= n; i++) { const t = a + (b - a) * i / n, y = H / 2 - hardyZ(t) / 4.2 * H * 0.44; i ? x.lineTo(i / n * W, y) : x.moveTo(0, y); }
  x.stroke();
  x.fillStyle = css(P.gold); for (const g of Z) { if (g > b) break; x.beginPath(); x.arc((g - a) / (b - a) * W, H / 2, 3.2 * d, 0, 7); x.fill(); }
}

/* relief: physical model in millimetres, also the source of the STL and DXF exports */
const G = D.grid, NS = G.sigma.length, DT = G.t[1] - G.t[0], WIN = 30;
const MM = { x: 40, y: 120, base: 3, unit: 4, lo: -2.5, hi: 1.5 };
const RS = { t0: 10, zs: 1.2, yaw: -0.62, pitch: 0.82, zoom: 1, flow: false };
const rowIndex = (t) => Math.max(0, Math.min(G.t.length - 1, Math.round(t / DT)));
const heightMM = (v, zs) => MM.base + zs * MM.unit * (Math.max(MM.lo, Math.min(MM.hi, v)) - MM.lo);
function buildMesh(t0, zs) {
  const r0 = rowIndex(t0), r1 = rowIndex(t0 + WIN), ny = r1 - r0 + 1, Pt = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < NS; i++) Pt.push([MM.x * i / (NS - 1), MM.y * j / (ny - 1), heightMM(G.log10abs[r0 + j][i], zs), G.log10abs[r0 + j][i]]);
  return { P: Pt, nx: NS, ny };
}
function solidTriangles(m) {
  const T = [], { P: Pt, nx, ny } = m, top = (i, j) => Pt[j * nx + i], bot = (i, j) => { const p = top(i, j); return [p[0], p[1], 0]; };
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const a = top(i, j), b = top(i + 1, j), c = top(i + 1, j + 1), dd = top(i, j + 1);
    T.push([a, b, c], [a, c, dd]);
    const A = bot(i, j), B = bot(i + 1, j), Cc = bot(i + 1, j + 1), Dd = bot(i, j + 1);
    T.push([A, Cc, B], [A, Dd, Cc]);
  }
  const wall = (p, q) => { const P0 = [p[0], p[1], 0], Q0 = [q[0], q[1], 0]; T.push([P0, Q0, q], [P0, q, p]); };
  for (let i = 0; i < nx - 1; i++) { wall(top(i, 0), top(i + 1, 0)); wall(top(i + 1, ny - 1), top(i, ny - 1)); }
  for (let j = 0; j < ny - 1; j++) { wall(top(nx - 1, j), top(nx - 1, j + 1)); wall(top(0, j + 1), top(0, j)); }
  return T;
}
function normal(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1;
  return n.map((k) => k / l);
}
function stlBinary(t0, zs) {
  const T = solidTriangles(buildMesh(t0, zs)), buf = new ArrayBuffer(84 + 50 * T.length), dv = new DataView(buf);
  const head = "Clepsydrion zeta relief binary STL, units mm";
  for (let i = 0; i < 80; i++) dv.setUint8(i, i < head.length ? head.charCodeAt(i) : 32);
  dv.setUint32(80, T.length, true); let o = 84;
  for (const [a, b, c] of T) { for (const v of [normal(a, b, c), a, b, c]) for (let k = 0; k < 3; k++) { dv.setFloat32(o, v[k], true); o += 4; } dv.setUint16(o, 0, true); o += 2; }
  return buf;
}
function dxfR12(t0, zs) {
  const m = buildMesh(t0, zs), L = [], g = (c, v) => L.push(String(c), String(v)), f = (x) => x.toFixed(4);
  g(0, "SECTION"); g(2, "HEADER"); g(9, "$ACADVER"); g(1, "AC1009"); g(9, "$EXTMIN"); g(10, f(0)); g(20, f(0)); g(30, f(0));
  g(9, "$EXTMAX"); g(10, f(MM.x)); g(20, f(MM.y)); g(30, f(MM.base + zs * MM.unit * (MM.hi - MM.lo))); g(0, "ENDSEC");
  const layers = [["RELIEF", 4], ["CRITICAL_LINE", 5], ["ZEROS", 2], ["FRAME", 8], ["ANNOTATION", 7]];
  g(0, "SECTION"); g(2, "TABLES"); g(0, "TABLE"); g(2, "LAYER"); g(70, layers.length);
  for (const [n, col] of layers) { g(0, "LAYER"); g(2, n); g(70, 0); g(62, col); g(6, "CONTINUOUS"); }
  g(0, "ENDTAB"); g(0, "ENDSEC"); g(0, "SECTION"); g(2, "ENTITIES");
  const { P: Pt, nx, ny } = m, at = (i, j) => Pt[j * nx + i];
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    g(0, "3DFACE"); g(8, "RELIEF");
    [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)].forEach((p, k) => { g(10 + k, f(p[0])); g(20 + k, f(p[1])); g(30 + k, f(p[2])); });
  }
  const ic = (NS - 1) / 2;
  g(0, "POLYLINE"); g(8, "CRITICAL_LINE"); g(66, 1); g(70, 8);
  for (let j = 0; j < ny; j++) { const p = at(ic, j); g(0, "VERTEX"); g(8, "CRITICAL_LINE"); g(10, f(p[0])); g(20, f(p[1])); g(30, f(p[2])); g(70, 32); }
  g(0, "SEQEND"); g(8, "CRITICAL_LINE");
  for (const z of Z) if (z >= t0 && z <= t0 + WIN) { g(0, "CIRCLE"); g(8, "ZEROS"); g(10, f(MM.x / 2)); g(20, f(MM.y * (z - t0) / WIN)); g(30, f(0)); g(40, f(0.8)); }
  for (const [a, b] of [[[0, 0], [MM.x, 0]], [[MM.x, 0], [MM.x, MM.y]], [[MM.x, MM.y], [0, MM.y]], [[0, MM.y], [0, 0]]]) {
    g(0, "LINE"); g(8, "FRAME"); g(10, f(a[0])); g(20, f(a[1])); g(30, f(0)); g(11, f(b[0])); g(21, f(b[1])); g(31, f(0));
  }
  g(0, "TEXT"); g(8, "ANNOTATION"); g(10, f(0)); g(20, f(-6)); g(30, f(0)); g(40, f(2.5));
  g(1, `CLEPSYDRION log10|zeta| relief t ${t0.toFixed(3)} to ${(t0 + WIN).toFixed(3)} sigma 0 to 1`);
  g(0, "ENDSEC"); g(0, "EOF");
  return L.join("\r\n") + "\r\n";
}
function drawRelief() {
  const cv = $("relief"), x = cv.getContext("2d"), d = fit(cv), W = cv.width, H = cv.height;
  x.fillStyle = css(P.bg); x.fillRect(0, 0, W, H);
  const m = buildMesh(RS.t0, RS.zs), { P: Pt, nx, ny } = m;
  const cy = Math.cos(RS.yaw), sy = Math.sin(RS.yaw), cp = Math.cos(RS.pitch), sp = Math.sin(RS.pitch), s = Math.min(W, H) / 125 * RS.zoom;
  const proj = (p) => { const X0 = p[0] - MM.x / 2, Y0 = p[1] - MM.y / 2, X = X0 * cy - Y0 * sy, Y = X0 * sy + Y0 * cy; return [W / 2 + X * s, H * 0.56 - (Y * cp * 0.55 + p[2] * sp) * s, Y * sp - p[2] * cp]; };
  const Q = Pt.map(proj), quads = [];
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const k = [j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i];
    quads.push([k, (Q[k[0]][2] + Q[k[2]][2]) / 2, (Pt[k[0]][3] + Pt[k[2]][3]) / 2]);
  }
  quads.sort((a, b) => b[1] - a[1]);
  for (const [k, , v] of quads) {
    const t = Math.max(0, Math.min(1, (v - MM.lo) / (MM.hi - MM.lo)));
    x.fillStyle = css(t < 0.18 ? mix(P.gold, P.low, t / 0.18) : mix(P.low, P.accent, ((t - 0.18) / 0.82) ** 1.4));
    x.beginPath(); x.moveTo(Q[k[0]][0], Q[k[0]][1]); for (let q = 1; q < 4; q++) x.lineTo(Q[k[q]][0], Q[k[q]][1]); x.closePath(); x.fill();
    x.strokeStyle = css(P.bg, 0.35); x.lineWidth = 0.5 * d; x.stroke();
  }
  const ic = (nx - 1) / 2;
  x.strokeStyle = css(P.accent); x.lineWidth = 1.6 * d; x.beginPath();
  for (let j = 0; j < ny; j++) { const p = Q[j * nx + ic]; j ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1]); } x.stroke();
  let nz = 0;
  for (const z of Z) {
    if (z < RS.t0) continue; if (z > RS.t0 + WIN) break; nz++;
    const y = MM.y * (z - RS.t0) / WIN, top = proj([MM.x / 2, y, MM.base + RS.zs * MM.unit * 4.5]), foot = proj([MM.x / 2, y, MM.base]);
    x.strokeStyle = css(P.gold); x.lineWidth = 1.2 * d; x.beginPath(); x.moveTo(foot[0], foot[1]); x.lineTo(top[0], top[1]); x.stroke();
    x.fillStyle = css(P.gold); x.beginPath(); x.arc(top[0], top[1], 3 * d, 0, 7); x.fill();
  }
  RS.inWindow = nz;
  if (view === "strip") inspect();
}

const HZ = { c: 7005.08, half: 1.2 };
function drawZ() {
  const cv = $("zplot"), x = cv.getContext("2d"), d = fit(cv), W = cv.width, H = cv.height, n = Math.min(1600, Math.round(W / d));
  const a = Math.max(10.01, HZ.c - HZ.half), b = HZ.c + HZ.half, ys = []; let mx = 0.2;
  for (let i = 0; i <= n; i++) { const v = hardyZ(a + (b - a) * i / n); ys.push(v); mx = Math.max(mx, Math.abs(v)); }
  const pad = 28 * d, X = (t) => (t - a) / (b - a) * W, Y = (v) => H / 2 - v / mx * (H / 2 - pad);
  x.fillStyle = css(P.bg); x.fillRect(0, 0, W, H);
  x.strokeStyle = css(P.line); x.lineWidth = d; x.beginPath(); x.moveTo(0, H / 2); x.lineTo(W, H / 2); x.stroke();
  x.strokeStyle = css(P.accent); x.lineWidth = 1.6 * d; x.beginPath(); ys.forEach((v, i) => { const px = i / n * W; i ? x.lineTo(px, Y(v)) : x.moveTo(px, Y(v)); }); x.stroke();
  let first = -1, count = 0;
  for (let i = 0; i < NZ; i++) {
    if (Z[i] < a) continue; if (Z[i] > b) break; if (first < 0) first = i; count++;
    const lp = LP.has(i + 1); x.fillStyle = css(lp ? P.gold : P.text2);
    x.beginPath(); x.arc(X(Z[i]), H / 2, (lp ? 4.5 : 3) * d, 0, 7); x.fill();
  }
  x.fillStyle = css(P.text2); x.font = axisFont(d);
  x.fillText(`|Z| up to ${mx.toFixed(4)}`, 10 * d, 18 * d);
  x.fillText(a.toFixed(2), 10 * d, H - 10 * d); const r = b.toFixed(2); x.fillText(r, W - x.measureText(r).width - 10 * d, H - 10 * d);
  HZ.first = first; HZ.count = count; HZ.max = mx;
  $("zCenterOut").textContent = HZ.c.toFixed(2); $("zHalfOut").textContent = HZ.half.toFixed(2);
  if (view === "hardy") inspect();
}

const XMAX = 60;
const psiExact = (() => {
  const lam = new Float64Array(XMAX + 1), sv = new Uint8Array(XMAX + 1);
  for (let p = 2; p <= XMAX; p++) if (!sv[p]) { for (let q = p * p; q <= XMAX; q += p) sv[q] = 1; for (let pk = p; pk <= XMAX; pk *= p) lam[pk] = Math.log(p); }
  const out = new Float64Array(XMAX + 1); for (let n = 1; n <= XMAX; n++) out[n] = out[n - 1] + lam[n]; return out;
})();
function psiN(x, N) {
  let s = 0; const lx = Math.log(x), r = Math.sqrt(x);
  for (let k = 0; k < N; k++) { const g = Z[k], ph = g * lx; s += 2 * r * (0.5 * Math.cos(ph) + g * Math.sin(ph)) / (0.25 + g * g); }
  return x - s - Math.log(TWO_PI) - 0.5 * Math.log(1 - 1 / (x * x));
}
let NPSI = 100;
function drawPsi() {
  const cv = $("psiplot"), x = cv.getContext("2d"), d = fit(cv), W = cv.width, H = cv.height;
  const X = (u) => (u - 2) / (XMAX - 2) * W, Y = (v) => H - 14 * d - v / (XMAX * 1.05) * (H - 28 * d);
  x.fillStyle = css(P.bg); x.fillRect(0, 0, W, H);
  x.strokeStyle = css(P.text2); x.lineWidth = 1.2 * d; x.beginPath();
  for (let n = 2; n <= XMAX; n++) { x.lineTo(X(n), Y(psiExact[n - 1])); x.lineTo(X(n), Y(psiExact[n])); } x.stroke();
  x.strokeStyle = css(P.gold); x.lineWidth = 1.5 * d; x.beginPath();
  for (let i = 0; i <= 700; i++) { const u = 2.01 + (XMAX - 2.02) * i / 700, y = Y(psiN(u, NPSI)); i ? x.lineTo(X(u), y) : x.moveTo(X(u), y); } x.stroke();
  x.font = axisFont(d); x.fillStyle = css(P.text2); x.fillText("exact staircase", 10 * d, 20 * d);
  x.fillStyle = css(P.gold); x.fillText(`sum over ${fmt(NPSI)} zero pairs`, 10 * d, 38 * d);
  $("nZerosOut").textContent = fmt(NPSI);
  if (view === "explicit") inspect();
}

/* ---------- views, inspector, tables ---------- */
let view = "overview", selected = -1;
const views = [...document.querySelectorAll(".sidebar [data-view]")].map((b) => b.dataset.view);
function show(name, opts = {}) {
  if (!views.includes(name)) return;
  const swap = () => {
    for (const v of views) $(`view-${v}`).hidden = v !== name;
    document.querySelectorAll(".sidebar [data-view]").forEach((b) => b.removeAttribute("aria-current"));
    document.querySelector(`.sidebar [data-view="${name}"]`).setAttribute("aria-current", "page");
    view = name; document.title = `${$(`view-${name}`).dataset.title} \u00b7 Clepsydrion`;
    draw(); inspect(); if (!opts.keepFocus) $("content").focus({ preventScroll: true });
  };
  if (document.startViewTransition && !reduceMotion.matches && name !== view) document.startViewTransition(swap); else swap();
}
function draw() {
  if (view === "overview") drawSpark(); else if (view === "strip") drawRelief(); else if (view === "hardy") drawZ();
  else if (view === "explicit") drawPsi(); else if (view === "zeros") renderRows();
}
const dl = (rows) => `<dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>`;
function inspect() {
  const M = D.meta, T = M.turing, el = $("inspectorBody"); let h = "";
  if (view === "overview" || view === "provenance") {
    h = `<section><h3>Completeness</h3>${dl([["zeros found", fmt(M.zeros)], ["Turing bound", T ? T.upper_bound.toFixed(4) : "not recorded"], ["window above T", T ? `${T.window}` : ""]])}
      <p>${T && T.proved ? "Turing's method bounds N(12000) below 12,520, and 12,519 sign changes were found, so the count is proved." : "The Turing bound is not recorded in this build."}</p></section>
      <section><h3>Kernel against mpmath</h3>${M.kernel_check ? dl([["samples", fmt(M.kernel_check.samples)], ["largest error / bound", M.kernel_check.max_ratio.toFixed(3)], ["median", M.kernel_check.median_ratio.toFixed(3)]]) : "<p>Not recorded.</p>"}
      <p>The bound is Gabcke's 0.011 t<sup>-7/4</sup> for the terms after C<sub>2</sub>.</p></section>`;
  } else if (view === "strip") {
    h = `<section><h3>Window</h3>${dl([["t from", RS.t0.toFixed(3)], ["t to", (RS.t0 + WIN).toFixed(3)], ["zeros inside", RS.inWindow ?? 0], ["height scale", RS.zs.toFixed(2)]])}</section>
      <section><h3>Model</h3><p>The solid is 40 by 120 mm with a 3 mm base. Exports are watertight: top surface, flat bottom and four walls, with outward normals.</p></section>`;
  } else if (view === "hardy") {
    const i = HZ.first;
    h = `<section><h3>Window</h3>${dl([["from", (HZ.c - HZ.half).toFixed(3)], ["to", (HZ.c + HZ.half).toFixed(3)], ["zeros", HZ.count ?? 0], ["first zero n", i >= 0 ? fmt(i + 1) : "none"], ["largest |Z|", (HZ.max ?? 0).toFixed(5)]])}</section>
      <section><h3>Kernel</h3><p>Main sum over n &le; &radic;(t/2&pi;) plus the remainder C<sub>0</sub> + C<sub>1</sub>/a + C<sub>2</sub>/a<sup>2</sup>, with C<sub>2</sub> built from the sixth derivative of &Psi; as in Siegel's 1932 paper.</p></section>`;
  } else if (view === "zeros" || view === "lehmer") {
    if (selected < 0) h = `<section><h3>Selection</h3><p>Select a zero to see its neighbours and to check its row against the Merkle root.</p></section>`;
    else {
      const proof = path(selected, 0, NZ), ok = verifyInclusion(selected, NZ, enc.encode(ZT[selected]), proof, M.merkle_root || merkleRoot());
      h = `<section><h3>Zero ${fmt(selected + 1)}</h3>${dl([["t", ZT[selected]], ["gap to next", selected + 1 < NZ ? (Z[selected + 1] - Z[selected]).toFixed(6) : "none"], ["normalised", selected + 1 < NZ ? gap(selected).toFixed(6) : "none"], ["Lehmer pair", LP.has(selected + 1) ? "yes" : "no"]])}</section>
        <section><h3>Merkle inclusion</h3>${dl([["proof length", `${proof.length} hashes`], ["root", `<code>${(M.merkle_root || merkleRoot()).slice(0, 16)}</code>`]])}
        <p class="verdict ${ok ? "" : "bad"}">${ok ? "This row is in the published table." : "This row does not match the published root."}</p></section>`;
    }
  } else if (view === "tests") {
    h = `<section><h3>Reading the results</h3><p>A prediction that fails is still a result. H2 failed because the test for a Lehmer pair is looser than the gap threshold that was chosen in advance. H3 failed because the error constant fitted on small x did not carry over to larger x.</p></section>`;
  } else if (view === "explicit") {
    const xs = [10.5, 30.5, 59.5], err = xs.map((u) => [u.toFixed(1), (psiN(u, NPSI) - psiExact[Math.floor(u)]).toFixed(4)]);
    h = `<section><h3>Error at sample points</h3>${dl(err.map(([u, e]) => [`x = ${u}`, e]))}</section><section><h3>Formula</h3><p>&psi;(x) = x &minus; &Sigma;<sub>&rho;</sub> x<sup>&rho;</sup>/&rho; &minus; log 2&pi; &minus; &frac12; log(1 &minus; x<sup>&minus;2</sup>), summed over the zeros in pairs.</p></section>`;
  }
  el.innerHTML = h;
}

function figures() {
  const M = D.meta, v = Object.fromEntries(D.verdicts.map((x) => [x.name, x]));
  const rows = [
    ["Zeros on the critical line", fmt(M.zeros), `with 0 < t \u2264 ${fmt(M.t_max)}`],
    ["Turing upper bound for N(12000)", M.turing ? M.turing.upper_bound.toFixed(3) : "n/a", "below 12,520, so no zero is missing"],
    ["Lehmer pairs", fmt(D.lehmer.length), "below height 11,800"],
    ["Small gaps under 0.1", v.H1 ? fmt(v.H1.detail.observed) : "", "random-matrix theory expects 13.4 to 13.6"],
  ];
  $("figures").innerHTML = rows.map(([k, n, s]) => `<div><dt>${k}</dt><dd>${n}<small>${s}</small></dd></div>`).join("");
  $("zeroCount").textContent = fmt(NZ);
}
function tests() {
  const text = {
    H1: ["Gaps follow random-matrix statistics", "The number of normalised gaps below 0.1 lies inside the 99% range for the Gaussian Unitary Ensemble, and far below the Poisson expectation.",
      (d) => [["gaps tested", fmt(d.gaps)], ["observed", d.observed], ["Wigner surmise expectation", d.wigner_surmise_expected ?? d.gue_expected], ["exact GUE expectation", d.gue_exact_expected ?? "13.62"], ["99% range", `${d.gue_interval_99[0]} to ${d.gue_interval_99[1]}`], ["Poisson expectation", fmt(d.poisson_expected, 1)]]],
    H2: ["Every Lehmer pair has normalised gap below 0.25", "Each pair found by the Csordas-Smith-Varga test should be closer than a quarter of the mean spacing.",
      (d) => [["pairs", fmt(d.lehmer_pairs)], ["widest normalised gap", d.max_normalized_gap_among_pairs], ["threshold", d.bound]]],
    H3: ["A fitted constant bounds the explicit-formula error", "The constant fitted on x \u2264 1000.5 should bound the error on held-out x from 1000.5 to 10000.5.",
      (d) => Object.entries(d).filter(([, w]) => typeof w !== "object").slice(0, 5).map(([k, w]) => [k.replaceAll("_", " "), typeof w === "number" ? +w.toFixed(6) : w])],
  };
  $("tests").innerHTML = D.verdicts.map((v) => {
    const [title, rule, rows] = text[v.name], kept = v.status === "SURVIVES";
    return `<article class="test"><header><h3>${v.name}. ${title}</h3><span class="outcome ${kept ? "kept" : "failed"}">${kept ? "Survives" : "Falsified"}</span></header><p class="lede">${rule}</p>${dl(rows(v.detail))}</article>`;
  }).join("");
}
function ledger() {
  const M = D.meta, rows = [
    ["Zero table", `${fmt(NZ)} rows in <code>${M.table}</code>, one ordinate per line to ten decimals.`],
    ["SHA-256 of the table", `<code>${M.zeros_sha256}</code>`],
    ["Merkle root (RFC 9162)", `<code>${M.merkle_root ?? "computed in this window"}</code><br>Any row can be proved to belong to the table with ${Math.ceil(Math.log2(NZ))} hashes or fewer, against ${fmt(NZ - 1)} for a linear chain.`],
    ["Literature corpus", `Twelve papers hashed in a linear SHA-256 chain with head <code>${M.corpus_chain_head}</code>.`],
    ["Reproduce", `<code>pip install -e certified</code>, then <code>clepsydrion-certified --tmax 12000 --out results</code> and <code>python -B verification/arb_certify.py results/zeros.txt</code>.`],
  ];
  $("ledger").innerHTML = rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
}

/* zero table: virtual list, 44 px rows */
const ROW = 44;
function renderRows() {
  const box = $("vlist"), space = $("vspace"); space.style.height = `${NZ * ROW}px`;
  const first = Math.max(0, Math.floor(box.scrollTop / ROW) - 6), last = Math.min(NZ, first + Math.ceil(box.clientHeight / ROW) + 12);
  let h = "";
  for (let i = first; i < last; i++) {
    const g = gap(i);
    h += `<div class="vrow" role="option" id="z${i}" data-i="${i}" aria-selected="${i === selected}" style="top:${i * ROW}px"><span${LP.has(i + 1) ? ' class="lp"' : ""}>${i + 1}</span><span>${ZT[i]}</span><span>${Number.isNaN(g) ? "" : g.toFixed(6)}</span></div>`;
  }
  space.innerHTML = h;
  if (selected >= 0) box.setAttribute("aria-activedescendant", `z${selected}`);
}
function selectZero(i, scroll = true) {
  selected = Math.max(0, Math.min(NZ - 1, i));
  if (scroll) { const box = $("vlist"); box.scrollTop = Math.max(0, selected * ROW - box.clientHeight / 2 + ROW / 2); }
  renderRows(); inspect();
}
let sortKey = "statistic", sortDir = 1;
function lehmerTable() {
  const rows = [...D.lehmer].sort((a, b) => sortDir * (a[sortKey] - b[sortKey]));
  document.querySelector("#lehmerTable tbody").innerHTML = rows.map((p) => `<tr tabindex="0" data-i="${p.index - 1}" data-t="${p.gamma_k + p.gap / 2}"><td>${p.index}</td><td>${p.gamma_k.toFixed(6)}</td><td>${p.gap.toFixed(6)}</td><td>${p.normalized_gap.toFixed(6)}</td><td>${p.statistic.toFixed(6)}</td></tr>`).join("");
  document.querySelectorAll("#lehmerTable th button").forEach((b) => (b.dataset.sort === sortKey ? b.setAttribute("aria-sort", sortDir > 0 ? "ascending" : "descending") : b.removeAttribute("aria-sort")));
}
function goHeight(t) { HZ.c = Math.max(12, Math.min(11998, t)); $("zCenter").value = HZ.c; show("hardy"); }

/* ---------- command menu and search ---------- */
function parseQuery(q) {
  const s = q.trim().toLowerCase();
  const tm = s.match(/^t\s*=?\s*([0-9.]+)$/) || (s.includes(".") && s.match(/^([0-9]+\.[0-9]*)$/));
  if (tm) { const t = +tm[1]; if (t > 10 && t < 12000) return { kind: "t", t }; }
  if (/^[0-9]+$/.test(s)) { const n = +s; if (n >= 1 && n <= NZ) return { kind: "zero", n }; }
  return null;
}
function runQuery(q) {
  const r = parseQuery(q); if (!r) return false;
  if (r.kind === "zero") { show("zeros"); selectZero(r.n - 1); } else goHeight(r.t);
  return true;
}
const COMMANDS = () => [
  ...views.map((v) => ({ label: `Go to ${$(`view-${v}`).dataset.title}`, run: () => show(v) })),
  { label: "Show or hide the inspector", key: "\u2325\u2318I", run: toggleInspector },
  { label: "Show or hide the sidebar", run: toggleSidebar },
  { label: "Export the relief as STL", run: () => exportCad("stl") },
  { label: "Export the relief as DXF", run: () => exportCad("dxf") },
  { label: "Use solid backgrounds", run: () => { $("solidMaterials").click(); } },
];
let cmdItems = [], cmdIndex = 0;
function renderCmd() {
  const q = $("cmdInput").value.trim(), r = parseQuery(q), list = COMMANDS().filter((c) => c.label.toLowerCase().includes(q.toLowerCase()));
  cmdItems = r ? [{ label: r.kind === "zero" ? `Open zero ${fmt(r.n)}` : `Plot Z(t) at t = ${r.t}`, run: () => runQuery(q) }, ...list] : list;
  cmdIndex = Math.min(cmdIndex, Math.max(0, cmdItems.length - 1));
  $("cmdList").innerHTML = cmdItems.map((c, i) => `<li role="option" id="cmd${i}" aria-selected="${i === cmdIndex}" data-i="${i}"><span>${c.label}</span>${c.key ? `<kbd>${c.key}</kbd>` : ""}</li>`).join("");
  $("cmdInput").setAttribute("aria-activedescendant", `cmd${cmdIndex}`);
}
function openCmd() { const d = $("command"); if (d.open) return; $("cmdInput").value = ""; cmdIndex = 0; renderCmd(); d.showModal(); $("cmdInput").focus(); }
function runCmd(i) { const c = cmdItems[i]; $("command").close(); if (c) c.run(); }

/* ---------- stored zip (no compression) so a DXF can travel where only common extensions are allowed ---------- */
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function storeZip(name, bytes) {
  const nm = enc.encode(name), crc = crc32(bytes), n = bytes.length;
  const local = new DataView(new ArrayBuffer(30)), cen = new DataView(new ArrayBuffer(46)), end = new DataView(new ArrayBuffer(22));
  [[0, 0x04034b50], [14, crc], [18, n], [22, n]].forEach(([o, v]) => local.setUint32(o, v, true));
  local.setUint16(4, 20, true); local.setUint16(26, nm.length, true);
  [[0, 0x02014b50], [16, crc], [20, n], [24, n]].forEach(([o, v]) => cen.setUint32(o, v, true));
  cen.setUint16(4, 20, true); cen.setUint16(6, 20, true); cen.setUint16(28, nm.length, true);
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, 1, true); end.setUint16(10, 1, true);
  end.setUint32(12, 46 + nm.length, true); end.setUint32(16, 30 + nm.length + n, true);
  return cat(new Uint8Array(local.buffer), nm, bytes, new Uint8Array(cen.buffer), nm, new Uint8Array(end.buffer));
}

/* ---------- toggles, export, toast ---------- */
function toggleInspector() { const w = $("window"), open = w.dataset.inspector !== "open"; w.dataset.inspector = open ? "open" : "closed"; $("inspectorToggle").setAttribute("aria-expanded", String(open)); setTimeout(draw, 650); }
function toggleSidebar() { const w = $("window"), open = w.dataset.sidebar === "closed"; w.dataset.sidebar = open ? "open" : "closed"; $("sidebarToggle").setAttribute("aria-expanded", String(open)); setTimeout(draw, 650); }
function toast(msg) { const t = $("toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast.h); toast.h = setTimeout(() => t.classList.remove("show"), 2200); }
function download(name, data, type) {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([data], { type })); a.download = name;
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}
const tag = () => `t${RS.t0.toFixed(3).replace(".", "p")}_z${RS.zs.toFixed(2).replace(".", "p")}`;
let DL; // the artifact host's downloads namespace, or null where the page runs on its own
function exportCad(kind) {
  const base = `clepsydrion_relief_${tag()}`;
  if (DL === undefined) {
    if (kind === "stl") { download(`${base}.stl`, stlBinary(RS.t0, RS.zs), "model/stl"); toast("STL saved"); }
    else { download(`${base}.dxf`, dxfR12(RS.t0, RS.zs), "application/dxf"); toast("DXF saved"); }
    return;
  }
  if (!DL) { toast("Saving files is not available in this view"); return; }
  const file = kind === "stl" ? { filename: `${base}.stl`, data: stlBinary(RS.t0, RS.zs) }
    : { filename: `${base}_dxf.zip`, data: storeZip(`${base}.dxf`, enc.encode(dxfR12(RS.t0, RS.zs))) };
  DL.save(file).then(() => toast(kind === "stl" ? "STL saved" : "DXF saved inside a zip file"))
    .catch((e) => toast(e && e.code === "declined" ? "Not saved" : "The file could not be saved here"));
}

/* ---------- wiring ---------- */
document.querySelectorAll(".sidebar [data-view]").forEach((b, i, all) => {
  b.addEventListener("click", () => show(b.dataset.view, { keepFocus: true }));
  b.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); const n = all[(i + (e.key === "ArrowDown" ? 1 : all.length - 1)) % all.length]; n.focus(); show(n.dataset.view, { keepFocus: true }); }
  });
});
$("inspectorToggle").onclick = toggleInspector; $("sidebarToggle").onclick = toggleSidebar; $("commandOpen").onclick = openCmd;
$("search").addEventListener("keydown", (e) => { if (e.key === "Enter") { if (runQuery(e.target.value)) e.target.blur(); else toast("Type a zero number from 1 to 12,519, or t followed by a height"); } });
$("cmdInput").addEventListener("input", () => { cmdIndex = 0; renderCmd(); });
$("cmdInput").addEventListener("keydown", (e) => {
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); cmdIndex = (cmdIndex + (e.key === "ArrowDown" ? 1 : cmdItems.length - 1)) % Math.max(1, cmdItems.length); renderCmd(); }
  else if (e.key === "Enter") { e.preventDefault(); runCmd(cmdIndex); }
});
$("cmdList").addEventListener("click", (e) => { const li = e.target.closest("li"); if (li) runCmd(+li.dataset.i); });
document.addEventListener("keydown", (e) => {
  const mod = e.metaKey || e.ctrlKey;
  if (mod && e.key.toLowerCase() === "k") { e.preventDefault(); openCmd(); }
  else if (mod && e.altKey && e.code === "KeyI") { e.preventDefault(); toggleInspector(); }
  else if (mod && e.altKey && e.code === "KeyF") { e.preventDefault(); $("search").focus(); }
});
$("solidMaterials").addEventListener("change", (e) => { document.body.classList.toggle("solid", e.target.checked); try { localStorage.setItem("clep.solid", e.target.checked ? "1" : "0"); } catch { /* storage off */ } });
try { if (localStorage.getItem("clep.solid") === "1") { $("solidMaterials").checked = true; document.body.classList.add("solid"); } } catch { /* storage off */ }

$("tStart").oninput = (e) => { RS.t0 = +e.target.value; $("tStartOut").textContent = RS.t0.toFixed(2); drawRelief(); };
$("zScale").oninput = (e) => { RS.zs = +e.target.value; $("zScaleOut").textContent = RS.zs.toFixed(2); drawRelief(); };
$("flow").onclick = () => { RS.flow = !RS.flow; $("flow").setAttribute("aria-pressed", String(RS.flow)); $("flow").textContent = RS.flow ? "Pause" : "Play"; if (RS.flow) tick(); };
function tick() { if (!RS.flow || view !== "strip") { RS.flow = false; $("flow").setAttribute("aria-pressed", "false"); $("flow").textContent = "Play"; return; } RS.t0 = RS.t0 >= 70 ? 0 : RS.t0 + (reduceMotion.matches ? 1 : 0.125); $("tStart").value = RS.t0; $("tStartOut").textContent = RS.t0.toFixed(2); drawRelief(); requestAnimationFrame(tick); }
$("exStl").onclick = () => exportCad("stl"); $("exDxf").onclick = () => exportCad("dxf");
const relief = $("relief"); let drag = null;
relief.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY, RS.yaw, RS.pitch]; relief.setPointerCapture(e.pointerId); relief.style.cursor = "grabbing"; });
relief.addEventListener("pointerup", () => { drag = null; relief.style.cursor = "grab"; });
relief.addEventListener("pointermove", (e) => { if (!drag) return; RS.yaw = drag[2] + (e.clientX - drag[0]) * 0.006; RS.pitch = Math.max(0.15, Math.min(1.45, drag[3] + (e.clientY - drag[1]) * 0.005)); drawRelief(); });
relief.addEventListener("wheel", (e) => { e.preventDefault(); RS.zoom = Math.max(0.5, Math.min(2.5, RS.zoom * (e.deltaY < 0 ? 1.08 : 0.926))); drawRelief(); }, { passive: false });
$("zCenter").oninput = (e) => { HZ.c = +e.target.value; drawZ(); };
$("zHalf").oninput = (e) => { HZ.half = +e.target.value; drawZ(); };
$("goLehmer").onclick = () => { HZ.c = 7005.08; HZ.half = 0.4; $("zCenter").value = HZ.c; $("zHalf").value = HZ.half; drawZ(); };
$("goFirst").onclick = () => { HZ.c = 14.6; HZ.half = 1.2; $("zCenter").value = HZ.c; $("zHalf").value = HZ.half; drawZ(); };
$("nZeros").oninput = (e) => { NPSI = Math.min(NZ, Math.round(10 ** +e.target.value)); drawPsi(); };
$("vlist").addEventListener("scroll", () => requestAnimationFrame(renderRows), { passive: true });
$("vlist").addEventListener("click", (e) => { const r = e.target.closest(".vrow"); if (r) selectZero(+r.dataset.i, false); });
$("vlist").addEventListener("keydown", (e) => {
  const step = { ArrowDown: 1, ArrowUp: -1, PageDown: 10, PageUp: -10, Home: -NZ, End: NZ }[e.key];
  if (step) { e.preventDefault(); selectZero((selected < 0 ? 0 : selected) + step); }
});
document.querySelector("#lehmerTable thead").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; sortDir = b.dataset.sort === sortKey ? -sortDir : 1; sortKey = b.dataset.sort; lehmerTable(); });
document.querySelector("#lehmerTable tbody").addEventListener("click", (e) => { const tr = e.target.closest("tr"); if (tr) { selected = +tr.dataset.i; HZ.half = 0.6; $("zHalf").value = 0.6; goHeight(+tr.dataset.t); } });
document.querySelector("#lehmerTable tbody").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.closest("tr")?.click(); });
matchMedia("(prefers-color-scheme: light)").addEventListener("change", () => { palette(); draw(); });
let rz; addEventListener("resize", () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(draw); });

new MutationObserver(() => { palette(); draw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
addEventListener("claude:export", (e) => e.detail.setRows("#vlist", Array.from(ZT, (t, i) => ({ n: String(i + 1), t, "normalised gap": i + 1 < NZ ? gap(i).toFixed(6) : "" }))));
if (window.claude && window.claude.use) setTimeout(() => { DL = null; window.claude.use("downloads").then((d) => { DL = d; }, () => { DL = null; }); }, 0);
if (innerWidth < 1180) { $("window").dataset.inspector = "closed"; $("inspectorToggle").setAttribute("aria-expanded", "false"); }
palette(); figures(); tests(); ledger(); lehmerTable();
function restore(s) {
  if (s && typeof s === "object") {
    if (typeof s.t0 === "number") { RS.t0 = s.t0; $("tStart").value = s.t0; $("tStartOut").textContent = s.t0.toFixed(2); }
    if (typeof s.zs === "number") { RS.zs = s.zs; $("zScale").value = s.zs; $("zScaleOut").textContent = s.zs.toFixed(2); }
    if (typeof s.c === "number") { HZ.c = s.c; $("zCenter").value = s.c; }
    if (typeof s.half === "number") { HZ.half = s.half; $("zHalf").value = s.half; }
    if (typeof s.npsi === "number") { NPSI = s.npsi; $("nZeros").value = Math.log10(Math.max(1, s.npsi)); }
    if (typeof s.selected === "number") selected = s.selected;
  }
  show(s && views.includes(s.view) ? s.view : "overview", { keepFocus: true });
}
const hot = window.claude && window.claude.hot;
if (hot && hot.snapshot) hot.snapshot(() => ({ view, t0: RS.t0, zs: RS.zs, c: HZ.c, half: HZ.half, npsi: NPSI, selected }));
if (hot && hot.ready) hot.ready(restore); else restore(hot && hot.data);
window.CLEP_API = { hardyZ, theta, stlBinary, dxfR12, storeZip, solidTriangles, buildMesh, psiN, merkleRoot, verifyInclusion, path, sha256, hex, show, RS, HZ, parseQuery };
