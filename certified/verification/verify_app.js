const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const URL = process.argv[2], OUT = process.argv[3];
(async () => {
  const browser = await chromium.launch();
  const result = { sizes: {}, errors: [] };
  for (const [w, h] of [[1280, 720], [1600, 960], [1920, 1080]]) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, acceptDownloads: true });
    const page = await ctx.newPage();
    page.on("console", (m) => { if (m.type() === "error") result.errors.push(m.text()); });
    page.on("pageerror", (e) => result.errors.push(String(e)));
    await page.goto(URL, { waitUntil: "networkidle" });
    await page.waitForTimeout(600);
    const r = await page.evaluate(() => {
      const de = document.documentElement, app = document.querySelector(".app");
      const blank = (id) => { const c = document.getElementById(id), x = c.getContext("2d"), d = x.getImageData(0, 0, c.width, c.height).data;
        const seen = new Set(); for (let i = 0; i < d.length; i += 4 * 97) seen.add(d[i] * 65536 + d[i + 1] * 256 + d[i + 2]); return seen.size; };
      return { innerH: innerHeight, appH: app.getBoundingClientRect().height, scrollH: de.scrollHeight, scrollW: de.scrollWidth, innerW: innerWidth,
        bg: getComputedStyle(document.body).backgroundColor, fontSG: document.fonts.check('16px "Space Grotesk"'), fontJB: document.fonts.check('12px "JetBrains Mono"'),
        headFont: getComputedStyle(document.querySelector(".mark")).fontFamily,
        colors: { relief: blank("relief"), z: blank("zplot"), psi: blank("psiplot") },
        lehmerRows: document.querySelectorAll("#lp tbody tr").length, tests: document.querySelectorAll("#tests b").length };
    });
    r.fits = r.appH === r.innerH && r.scrollH <= r.innerH && r.scrollW <= r.innerW;
    result.sizes[`${w}x${h}`] = r;
    if (w === 1600) {
      // interactions
      const box = await page.locator("#relief").boundingBox();
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await page.mouse.down();
      await page.mouse.move(box.x + box.width / 2 + 120, box.y + box.height / 2 - 40, { steps: 6 }); await page.mouse.up();
      const yaw = await page.evaluate(() => window.CLEP_API.state.yaw);
      await page.click("#play"); await page.waitForTimeout(700); await page.click("#play");
      const t0 = await page.evaluate(() => window.CLEP_API.state.t0);
      await page.locator("#lp tbody tr").first().click();
      const zc = await page.inputValue("#zCenter");
      await page.locator("#nZeros").fill("3.5"); await page.dispatchEvent("#nZeros", "input");
      const nlab = await page.textContent("#nLab");
      await page.locator("#tStart").fill("10"); await page.dispatchEvent("#tStart", "input");
      result.interact = { yawChanged: Math.abs(yaw + 0.62) > 0.05, flowAdvanced: t0 > 10, zCenterFromLehmer: zc, nLab: nlab };
      const exp = {};
      for (const id of ["exStl", "exDxf", "exCsv", "exJson"]) {
        const [dl] = await Promise.all([page.waitForEvent("download"), page.click("#" + id)]);
        const f = path.join(OUT, dl.suggestedFilename()); await dl.saveAs(f); exp[id] = { file: path.basename(f), bytes: fs.statSync(f).size };
      }
      result.exports = exp;
      // user-facing screenshot at 2x
      const ctx2 = await browser.newContext({ viewport: { width: 1600, height: 960 }, deviceScaleFactor: 2 });
      const p2 = await ctx2.newPage(); await p2.goto(URL, { waitUntil: "networkidle" }); await p2.waitForTimeout(800);
      await p2.locator("#lp tbody tr").first().click(); await p2.waitForTimeout(200);
      await p2.screenshot({ path: path.join(OUT, "clepsydrion_app_1600x960.png") }); await ctx2.close();
    }
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, "browser_result.json"), JSON.stringify(result, null, 1));
  console.log(JSON.stringify(result, null, 1));
})();
