"use strict";
/* Clepsydrion desktop client. Data from data.js (window.CLEP_DATA). */
const D = window.CLEP_DATA;
const C = { giltText: "#E7CA9A", void: "#0B1017", panel: "#101924", rule: "#22344A", ink: "#E6EEF5", ink2: "#C3D2DF", cryo: "#38D4F2", gilt: "#D4A14B" };
const $ = (id) => document.getElementById(id);
const G = D.grid, NS = G.sigma.length, DT = G.t[1] - G.t[0];
const WIN = 30;                      // t window width
const state = { t0: 10, zs: 1.2, yaw: -0.62, pitch: 0.82, zoom: 1, flow: false };

/* ---------- geometry: physical relief in millimetres ---------- */
const MM = { x: 40, y: 120, base: 3, unit: 4, lo: -2.5, hi: 1.5 };
function rowIndex(t) { return Math.max(0, Math.min(G.t.length - 1, Math.round(t / DT))); }
function heightMM(v, zs) { const c = Math.max(MM.lo, Math.min(MM.hi, v)); return MM.base + zs * MM.unit * (c - MM.lo); }
function buildMesh(t0, zs) {
  const r0 = rowIndex(t0), r1 = rowIndex(t0 + WIN), ny = r1 - r0 + 1;
  const P = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < NS; i++)
    P.push([MM.x * i / (NS - 1), MM.y * j / (ny - 1), heightMM(G.log10abs[r0 + j][i], zs), G.log10abs[r0 + j][i]]);
  return { P, nx: NS, ny, r0, r1 };
}
/* watertight solid: top surface, flat bottom, four walls; outward normals */
function solidTriangles(m) {
  const T = [], { P, nx, ny } = m, top = (i, j) => P[j * nx + i];
  const bot = (i, j) => { const p = top(i, j); return [p[0], p[1], 0]; };
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const a = top(i, j), b = top(i + 1, j), c = top(i + 1, j + 1), d = top(i, j + 1);
    T.push([a, b, c], [a, c, d]);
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
  const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const l = Math.hypot(n[0], n[1], n[2]) || 1; return [n[0] / l, n[1] / l, n[2] / l];
}
function stlBinary(t0, zs) {
  const T = solidTriangles(buildMesh(t0, zs));
  const buf = new ArrayBuffer(84 + 50 * T.length), dv = new DataView(buf);
  const head = "Clepsydrion zeta relief binary STL, units mm";
  for (let i = 0; i < 80; i++) dv.setUint8(i, i < head.length ? head.charCodeAt(i) : 32);
  dv.setUint32(80, T.length, true);
  let o = 84;
  for (const [a, b, c] of T) {
    for (const v of [normal(a, b, c), a, b, c]) for (let k = 0; k < 3; k++) { dv.setFloat32(o, v[k], true); o += 4; }
    dv.setUint16(o, 0, true); o += 2;
  }
  return buf;
}
function dxfR12(t0, zs) {
  const m = buildMesh(t0, zs), L = [];
  const g = (c, v) => L.push(String(c), String(v));
  const f = (x) => x.toFixed(4);
  g(0, "SECTION"); g(2, "HEADER"); g(9, "$ACADVER"); g(1, "AC1009"); g(9, "$EXTMIN"); g(10, f(0)); g(20, f(0)); g(30, f(0));
  g(9, "$EXTMAX"); g(10, f(MM.x)); g(20, f(MM.y)); g(30, f(MM.base + zs * MM.unit * (MM.hi - MM.lo))); g(0, "ENDSEC");
  const layers = [["RELIEF", 4], ["CRITICAL_LINE", 5], ["ZEROS", 2], ["FRAME", 8], ["ANNOTATION", 7]];
  g(0, "SECTION"); g(2, "TABLES"); g(0, "TABLE"); g(2, "LAYER"); g(70, layers.length);
  for (const [n, col] of layers) { g(0, "LAYER"); g(2, n); g(70, 0); g(62, col); g(6, "CONTINUOUS"); }
  g(0, "ENDTAB"); g(0, "ENDSEC");
  g(0, "SECTION"); g(2, "ENTITIES");
  const { P, nx, ny } = m, at = (i, j) => P[j * nx + i];
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
    g(0, "3DFACE"); g(8, "RELIEF");
    q.forEach((p, k) => { g(10 + k, f(p[0])); g(20 + k, f(p[1])); g(30 + k, f(p[2])); });
  }
  const ic = (NS - 1) / 2;
  g(0, "POLYLINE"); g(8, "CRITICAL_LINE"); g(66, 1); g(70, 8);
  for (let j = 0; j < ny; j++) { const p = at(ic, j); g(0, "VERTEX"); g(8, "CRITICAL_LINE"); g(10, f(p[0])); g(20, f(p[1])); g(30, f(p[2])); g(70, 32); }
  g(0, "SEQEND"); g(8, "CRITICAL_LINE");
  for (const z of D.zeros) if (z >= t0 && z <= t0 + WIN) {
    const y = MM.y * (z - t0) / WIN;
    g(0, "CIRCLE"); g(8, "ZEROS"); g(10, f(MM.x / 2)); g(20, f(y)); g(30, f(0)); g(40, f(0.8));
  }
  for (const [a, b] of [[[0, 0], [MM.x, 0]], [[MM.x, 0], [MM.x, MM.y]], [[MM.x, MM.y], [0, MM.y]], [[0, MM.y], [0, 0]]]) {
    g(0, "LINE"); g(8, "FRAME"); g(10, f(a[0])); g(20, f(a[1])); g(30, f(0)); g(11, f(b[0])); g(21, f(b[1])); g(31, f(0));
  }
  g(0, "TEXT"); g(8, "ANNOTATION"); g(10, f(0)); g(20, f(-6)); g(30, f(0)); g(40, f(2.5));
  g(1, `CLEPSYDRION log10|zeta| relief t ${t0.toFixed(3)} to ${(t0 + WIN).toFixed(3)} sigma 0 to 1`);
  g(0, "ENDSEC"); g(0, "EOF");
  return L.join("\r\n") + "\r\n";
}
function download(name, data, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type })); a.download = name;
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}

/* ---------- relief view ---------- */
const rc = $("relief"), rx = rc.getContext("2d");
function fit(cv) { const r = cv.getBoundingClientRect(), d = window.devicePixelRatio || 1; cv.width = Math.max(1, r.width * d); cv.height = Math.max(1, r.height * d); return d; }
function mixHex(a, b, t) {
  const pa = [1, 3, 5].map((k) => parseInt(a.slice(k, k + 2), 16)), pb = [1, 3, 5].map((k) => parseInt(b.slice(k, k + 2), 16));
  return `rgb(${pa.map((v, k) => Math.round(v + (pb[k] - v) * t)).join(",")})`;
}
function drawRelief() {
  const d = fit(rc), W = rc.width, H = rc.height;
  rx.fillStyle = C.void; rx.fillRect(0, 0, W, H);
  const m = buildMesh(state.t0, state.zs), { P, nx, ny } = m;
  const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw), cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
  const s = Math.min(W, H) / 125 * state.zoom;
  const proj = (p) => {
    const x = p[0] - MM.x / 2, y = p[1] - MM.y / 2, z = p[2];
    const X = x * cy - y * sy, Y = x * sy + y * cy;
    return [W / 2 + X * s, H * 0.56 - (Y * cp * 0.55 + z * sp) * s, Y * sp - z * cp];
  };
  const Q = P.map(proj), quads = [];
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const k = [j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i];
    quads.push([k, (Q[k[0]][2] + Q[k[2]][2]) / 2, (P[k[0]][3] + P[k[2]][3]) / 2]);
  }
  quads.sort((a, b) => b[1] - a[1]);
  for (const [k, , v] of quads) {
    const t = Math.max(0, Math.min(1, (v - MM.lo) / (MM.hi - MM.lo)));
    rx.fillStyle = t < 0.18 ? mixHex(C.gilt, "#1A2633", t / 0.18) : mixHex("#13202C", C.cryo, Math.pow((t - 0.18) / 0.82, 1.4));
    rx.beginPath(); rx.moveTo(Q[k[0]][0], Q[k[0]][1]); for (let q = 1; q < 4; q++) rx.lineTo(Q[k[q]][0], Q[k[q]][1]); rx.closePath(); rx.fill();
    rx.strokeStyle = "rgba(11,16,23,0.35)"; rx.lineWidth = 0.5 * d; rx.stroke();
  }
  const ic = (nx - 1) / 2;
  rx.strokeStyle = C.cryo; rx.lineWidth = 1.6 * d; rx.beginPath();
  for (let j = 0; j < ny; j++) { const p = Q[j * nx + ic]; j ? rx.lineTo(p[0], p[1]) : rx.moveTo(p[0], p[1]); } rx.stroke();
  let nz = 0;
  for (const z of D.zeros) {
    if (z < state.t0 || z > state.t0 + WIN) continue; nz++;
    const y = MM.y * (z - state.t0) / WIN, top = proj([MM.x / 2, y, MM.base + state.zs * MM.unit * 4.5]), foot = proj([MM.x / 2, y, MM.base]);
    rx.strokeStyle = C.gilt; rx.lineWidth = 1.2 * d; rx.beginPath(); rx.moveTo(foot[0], foot[1]); rx.lineTo(top[0], top[1]); rx.stroke();
    rx.fillStyle = C.gilt; rx.beginPath(); rx.arc(top[0], top[1], 3 * d, 0, 7); rx.fill();
  }
  $("hT0").textContent = state.t0.toFixed(2); $("hT1").textContent = (state.t0 + WIN).toFixed(2); $("hZ").textContent = nz;
}

/* ---------- Riemann-Siegel Z(t) in the client (C0 correction) ---------- */
function theta(t) { return 0.5 * t * Math.log(t / (2 * Math.PI)) - 0.5 * t - Math.PI / 8 + 1 / (48 * t) + 7 / (5760 * t ** 3); }
function hardyZ(t) {
  const a = Math.sqrt(t / (2 * Math.PI)), N = Math.floor(a), p = a - N, th = theta(t);
  let s = 0; for (let n = 1; n <= N; n++) s += Math.cos(th - t * Math.log(n)) / Math.sqrt(n);
  let den = Math.cos(2 * Math.PI * p); if (Math.abs(den) < 1e-9) den = 1e-9;
  const c0 = Math.cos(2 * Math.PI * (p * p - p - 1 / 16)) / den;
  return 2 * s + (N % 2 ? 1 : -1) * Math.pow(a, -0.5) * c0;
}
const zc = $("zplot"), zx = zc.getContext("2d");
function drawZ() {
  const d = fit(zc), W = zc.width, H = zc.height, c = +$("zCenter").value, half = 1.2, n = 900;
  zx.fillStyle = C.void; zx.fillRect(0, 0, W, H);
  const ys = []; let mx = 0.5;
  for (let i = 0; i <= n; i++) { const t = c - half + 2 * half * i / n, v = hardyZ(t); ys.push(v); mx = Math.max(mx, Math.abs(v)); }
  const X = (t) => (t - c + half) / (2 * half) * W, Y = (v) => H / 2 - v / mx * H * 0.42;
  zx.strokeStyle = C.rule; zx.lineWidth = d; zx.beginPath(); zx.moveTo(0, H / 2); zx.lineTo(W, H / 2); zx.stroke();
  const lp = new Set(); D.lehmer.forEach((p) => { lp.add(p.index); lp.add(p.index + 1); });
  D.zeros.forEach((z, i) => { if (z > c - half && z < c + half) { zx.fillStyle = lp.has(i + 1) ? C.gilt : C.ink2; zx.beginPath(); zx.arc(X(z), H / 2, (lp.has(i + 1) ? 4 : 2.5) * d, 0, 7); zx.fill(); } });
  zx.strokeStyle = C.cryo; zx.lineWidth = 1.5 * d; zx.beginPath();
  ys.forEach((v, i) => { const x = i / n * W; i ? zx.lineTo(x, Y(v)) : zx.moveTo(x, Y(v)); }); zx.stroke();
  zx.fillStyle = C.ink2; zx.font = `${11 * d}px "JetBrains Mono"`;
  zx.fillText(`max |Z| ${mx.toFixed(3)}`, 6 * d, 14 * d);
  $("zWin").textContent = `t ${(c - half).toFixed(2)} to ${(c + half).toFixed(2)}`; $("zCv").textContent = c.toFixed(2);
}

/* ---------- explicit formula ---------- */
const XMAX = 60, psiExact = (() => {
  const lam = new Float64Array(XMAX + 1), sv = new Uint8Array(XMAX + 1);
  for (let p = 2; p <= XMAX; p++) if (!sv[p]) { for (let q = p * p; q <= XMAX; q += p) sv[q] = 1; for (let pk = p; pk <= XMAX; pk *= p) lam[pk] = Math.log(p); }
  const out = new Float64Array(XMAX + 1); for (let n = 1; n <= XMAX; n++) out[n] = out[n - 1] + lam[n]; return out;
})();
function psiN(x, N) {
  let s = 0; const lx = Math.log(x), r = Math.sqrt(x);
  for (let k = 0; k < N; k++) { const g = D.zeros[k], ph = g * lx; s += 2 * r * (0.5 * Math.cos(ph) + g * Math.sin(ph)) / (0.25 + g * g); }
  return x - s - Math.log(2 * Math.PI) - 0.5 * Math.log(1 - 1 / (x * x));
}
const pc = $("psiplot"), px = pc.getContext("2d");
function drawPsi() {
  const d = fit(pc), W = pc.width, H = pc.height, N = Math.min(D.zeros.length, Math.round(10 ** +$("nZeros").value));
  px.fillStyle = C.void; px.fillRect(0, 0, W, H);
  const X = (x) => (x - 2) / (XMAX - 2) * W, Y = (v) => H - 8 * d - v / (XMAX * 1.05) * (H - 16 * d);
  px.strokeStyle = C.ink2; px.lineWidth = 1.2 * d; px.beginPath();
  for (let n = 2; n <= XMAX; n++) { px.lineTo(X(n), Y(psiExact[n - 1])); px.lineTo(X(n), Y(psiExact[n])); } px.stroke();
  px.strokeStyle = C.gilt; px.lineWidth = 1.4 * d; px.beginPath();
  for (let i = 0; i <= 700; i++) { const x = 2.01 + (XMAX - 2.02) * i / 700, y = Y(psiN(x, N)); i ? px.lineTo(X(x), y) : px.moveTo(X(x), y); } px.stroke();
  px.fillStyle = C.ink2; px.font = `${11 * d}px "JetBrains Mono"`;
  px.fillText("exact step", 8 * d, 16 * d); px.fillStyle = C.giltText; px.fillText(`explicit, ${N} zero pairs`, 8 * d, 30 * d);
  $("nLab").textContent = `N = ${N}`;
}

/* ---------- tables ---------- */
function fillTables() {
  $("fZeros").textContent = D.meta.zeros.toLocaleString("en-US"); $("fT").textContent = D.meta.t_max;
  $("fHash").textContent = D.meta.zeros_sha256.slice(0, 12);
  const tb = document.querySelector("#lp tbody");
  [...D.lehmer].sort((a, b) => a.statistic - b.statistic).slice(0, 6).forEach((p) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${p.index}</td><td>${p.gamma_k.toFixed(4)}</td><td>${p.gap.toFixed(4)}</td><td>${p.normalized_gap.toFixed(4)}</td><td>${p.statistic.toFixed(4)}</td>`;
    tr.style.cursor = "pointer"; tr.onclick = () => { $("zCenter").value = (p.gamma_k + p.gap / 2).toFixed(2); drawZ(); };
    tb.appendChild(tr);
  });
  $("lpN").textContent = `${D.lehmer.length} found`;
  $("tests").innerHTML = D.verdicts.map((v) => `<b class="${v.status === "SURVIVES" ? "ok" : "no"}">${v.name} ${v.status.toLowerCase()}</b><span>${v.summary}</span>`).join("");
}

/* ---------- interaction ---------- */
let drag = null;
rc.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY, state.yaw, state.pitch]; rc.setPointerCapture(e.pointerId); rc.style.cursor = "grabbing"; });
rc.addEventListener("pointerup", () => { drag = null; rc.style.cursor = "grab"; });
rc.addEventListener("pointermove", (e) => {
  if (drag) { state.yaw = drag[2] + (e.clientX - drag[0]) * 0.006; state.pitch = Math.max(0.15, Math.min(1.45, drag[3] + (e.clientY - drag[1]) * 0.005)); drawRelief(); }
  const r = rc.getBoundingClientRect(); $("cursor").textContent = `view yaw ${state.yaw.toFixed(2)} rad, pitch ${state.pitch.toFixed(2)} rad, pointer ${Math.round(e.clientX - r.left)}, ${Math.round(e.clientY - r.top)}`;
});
rc.addEventListener("wheel", (e) => { e.preventDefault(); state.zoom = Math.max(0.5, Math.min(2.5, state.zoom * (e.deltaY < 0 ? 1.08 : 0.926))); drawRelief(); }, { passive: false });
$("tStart").oninput = (e) => { state.t0 = +e.target.value; drawRelief(); };
$("zScale").oninput = (e) => { state.zs = +e.target.value; drawRelief(); };
$("zCenter").oninput = drawZ; $("nZeros").oninput = drawPsi;
$("play").onclick = () => { state.flow = !state.flow; $("play").setAttribute("aria-pressed", String(state.flow)); $("play").textContent = state.flow ? "Hold" : "Flow"; if (state.flow) tick(); };
function tick() { if (!state.flow) return; state.t0 = state.t0 >= 70 ? 0 : state.t0 + 0.125; $("tStart").value = state.t0; drawRelief(); requestAnimationFrame(tick); }
const tag = () => `t${state.t0.toFixed(3).replace(".", "p")}_z${state.zs.toFixed(2).replace(".", "p")}`;
$("exStl").onclick = () => { download(`clepsydrion_relief_${tag()}.stl`, stlBinary(state.t0, state.zs), "model/stl"); $("stat").textContent = "STL written"; };
$("exDxf").onclick = () => { download(`clepsydrion_relief_${tag()}.dxf`, dxfR12(state.t0, state.zs), "application/dxf"); $("stat").textContent = "DXF written"; };
$("exCsv").onclick = () => download("clepsydrion_zeros.csv", "n,gamma\n" + D.zeros.map((g, i) => `${i + 1},${g}`).join("\n") + "\n", "text/csv");
$("exJson").onclick = () => download("clepsydrion_results.json", JSON.stringify({ meta: D.meta, verdicts: D.verdicts, lehmer: D.lehmer }, null, 1), "application/json");
function all() { drawRelief(); drawZ(); drawPsi(); }
window.addEventListener("resize", all);
window.CLEP_API = { stlBinary, dxfR12, solidTriangles, buildMesh, hardyZ, psiN, state };
fillTables();
document.fonts.ready.then(all); all();
