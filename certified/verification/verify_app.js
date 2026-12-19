// Pass 2 of the frontend audit: four viewports, overflow, target sizes, console errors, kernel accuracy,
// Merkle verification in the page, every view rendered, CAD exports. Usage: node verify_app.js URL OUTDIR
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const URL = process.argv[2], OUT = process.argv[3];
const REF = { 1000: 0.9977946375215866, 7005.06: -0.0012754713068636888, 10000: -0.34139472423120854 };
(async () => {
  const browser = await chromium.launch();
  const result = { viewports: {}, errors: [] };
  for (const [w, h] of [[1440, 900], [940, 900], [768, 1024], [390, 844]]) {
    for (const scheme of ["dark", "light"]) {
      const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, colorScheme: scheme, acceptDownloads: true });
      const page = await ctx.newPage();
      page.on("console", (m) => { if (m.type() === "error") result.errors.push(`${w}x${h} ${m.text()}`); });
      page.on("pageerror", (e) => result.errors.push(`${w}x${h} ${e}`));
      await page.goto(URL, { waitUntil: "load" });
      await page.waitForTimeout(300);
      const per = {};
      for (const v of ["overview", "strip", "hardy", "zeros", "lehmer", "tests", "explicit", "provenance"]) {
        await page.evaluate((x) => window.CLEP_API.show(x, { keepFocus: true }), v);
        await page.waitForTimeout(v === "overview" ? 750 : 450);
        per[v] = await page.evaluate(() => {
          const de = document.documentElement, small = [], overlaps = 0;
          for (const el of document.querySelectorAll("button, input[type=range], input[type=checkbox], .vrow, #lehmerTable tbody tr")) {
            const r = el.getBoundingClientRect(); if (!r.width || !r.height || el.closest("[hidden]") || getComputedStyle(el).visibility === "hidden") continue;
            const tgt = el.type === "checkbox" ? el.closest("label").getBoundingClientRect() : r;
            if (tgt.height < 44 || tgt.width < 44) small.push(`${el.id || el.textContent.trim().slice(0, 20) || el.className}:${Math.round(tgt.width)}x${Math.round(tgt.height)}`);
          }
          const canv = [...document.querySelectorAll(".view:not([hidden]) canvas")].map((c) => {
            const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data, seen = new Set();
            for (let i = 0; i < d.length; i += 4 * 211) seen.add(d[i] * 65536 + d[i + 1] * 256 + d[i + 2]); return seen.size;
          });
          return { scrollW: de.scrollWidth, innerW: innerWidth, bodyScrollH: document.body.scrollHeight, innerH: innerHeight,
            smallTargets: small.slice(0, 6), smallCount: small.length, canvasColours: canv, overlaps };
        });
      }
      const shot = path.join(OUT, `app_${w}x${h}_${scheme}.png`);
      await page.evaluate(() => window.CLEP_API.show("hardy", { keepFocus: true })); await page.waitForTimeout(700);
      await page.screenshot({ path: shot });
      result.viewports[`${w}x${h}_${scheme}`] = { views: per, overflowX: Object.values(per).some((r) => r.scrollW > r.innerW), screenshot: path.basename(shot) };
      if (w === 1440 && scheme === "dark") {
        result.kernel = await page.evaluate((ref) => Object.fromEntries(Object.entries(ref).map(([t, z]) => [t, Math.abs(window.CLEP_API.hardyZ(+t) - z)])), REF);
        result.merkle = await page.evaluate(() => { const t0 = performance.now(), r = window.CLEP_API.merkleRoot(); return { root: r, published: window.CLEP_DATA.meta.merkle_root, ms: Math.round(performance.now() - t0) }; });
        await page.evaluate(() => window.CLEP_API.show("zeros", { keepFocus: true })); await page.waitForTimeout(500);
        await page.fill("#search", "6709"); await page.press("#search", "Enter"); await page.waitForTimeout(500);
        result.selectedRow = await page.textContent("#inspectorBody");
        await page.keyboard.press("Control+k"); await page.waitForTimeout(400);
        result.commandOpen = await page.evaluate(() => document.getElementById("command").open);
        await page.keyboard.type("t 7005.08"); await page.keyboard.press("Enter"); await page.waitForTimeout(700);
        result.afterCommand = await page.evaluate(() => ({ view: document.querySelector(".sidebar [aria-current=page]").dataset.view, c: window.CLEP_API.HZ.c }));
        await page.evaluate(() => window.CLEP_API.show("strip", { keepFocus: true })); await page.waitForTimeout(500);
        const exp = {};
        for (const id of ["exStl", "exDxf"]) { const [dl] = await Promise.all([page.waitForEvent("download"), page.click(`#${id}`)]); const f = path.join(OUT, dl.suggestedFilename()); await dl.saveAs(f); exp[id] = { file: path.basename(f), bytes: fs.statSync(f).size }; }
        result.exports = exp;
      }
      await ctx.close();
    }
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, "browser_result.json"), JSON.stringify(result, null, 1));
  console.log(JSON.stringify({ errors: result.errors, kernel: result.kernel, merkle: result.merkle, overflow: Object.fromEntries(Object.entries(result.viewports).map(([k, v]) => [k, v.overflowX])),
    small: Object.fromEntries(Object.entries(result.viewports).map(([k, v]) => [k, Object.values(v.views).reduce((s, r) => s + r.smallCount, 0)])), cmd: result.commandOpen, after: result.afterCommand, exports: result.exports }, null, 1));
})();
