// Optional offline reader regression. Run with Playwright and Chromium.
"use strict";
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
  try {
    const page = await browser.newPage({ offline: true });
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.goto(pathToFileURL(path.join(__dirname, "../docs/iraq-export-markets.html")).href);
    for (const width of [390, 1280]) {
      await page.setViewportSize({width, height:900});
      assert.equal(await page.evaluate(() => document.body.scrollWidth), width);
      assert.match(await page.locator("#impact").innerText(), /9\.99m/);
      assert.match(await page.locator("#required").innerText(), /53\.33m/);
      if (process.env.PREVIEW) await page.screenshot({path:path.join(process.env.PREVIEW, "markets-"+width+".png")});
    }
    const totals = await page.evaluate(() => {
      let rows=0, partners=0;
      const get=k=>document.getElementById(k);
      const set=(k,v)=>{get(k).value=v;get(k).dispatchEvent(new Event("change"))};
      const values=k=>Array.from(get(k).options, option=>option.value);
      const check=(id)=>{if(/NaN|undefined/.test(get(id).textContent))throw Error(id)};
      for(const name of values("experiment")){
        set("experiment",name);
        for(const response of values("effect")){
          set("effect",response);
          for(const effort of values("effort")){
            set("effort",effort);
            for(const year of values("period")){
              set("period",year);
              check("outreach");
              rows++;
            }
          }
        }
      }
      for (const funding of values("funding")){
        set("funding",funding);
        for(const country of values("partner")){
          set("partner",country);
          for(const year of values("period")){
            set("period",year);
            check("projectSales");check("projectCosts");partners++;
          }
        }
      }
      return [rows,partners];
    });
    assert.deepEqual(totals,[95*24,11*2*24]);
    await page.selectOption("#experiment","Open wallet");
    await page.selectOption("#effect","100");
    await page.selectOption("#effort","136");
    assert.match(await page.locator("#warning").innerText(), /reserves remain below/);
    await page.selectOption("#effect","50");
    assert.match(await page.locator("#warning").innerText(), /170/);
    await page.selectOption("#experiment","Local service");
    assert.match(await page.locator("#warning").innerText(), /135/);
    await page.selectOption("#effect","0");
    await page.selectOption("#experiment","Open wallet");
    await page.selectOption("#effort","200");
    assert.match(await page.locator("#warning").innerText(), /Export income falls/);
    assert.match(await page.locator("#warning").innerText(), /unfilled/);
    const count = await page.evaluate(() => {
      let count = 0;
      const id = key => document.getElementById(key);
      for (const scenario of id("scenario").options) {
        id("scenario").value = scenario.value;
        for (const year of id("year").options) {
          id("year").value = year.value;
          id("year").dispatchEvent(new Event("change"));
          id("copy").click();
          const size = id("size").valueAsNumber;
          if (!(size > 0) || /NaN|undefined/.test(document.body.innerText)) throw Error(scenario.value);
          const required = Number(id("required").textContent.replace(/[^.0-9]/g,""));
          if (Math.abs(required - (size*.035+5)/.75) > .0051) throw Error(year.value);
          count++;
        }
      }
      return count;
    });
    assert.equal(count, 29*24);
    for (const place of ["Jordan","UAE","India"]) {
      await page.selectOption("#country",place);
      assert.doesNotMatch(await page.locator("#pilot").innerText(), /NaN/);
    }
    await page.click("#restore");
    assert.equal(await page.locator("#net").innerText(), "$20.00m");
    await page.fill("#shift", "10");
    assert.equal(await page.locator("#net").innerText(), "−$15.00m");
    await page.fill("#retain","0");
    assert.equal(await page.locator("#required").innerText(),"No finite amount");
    await page.fill("#saved","200");
    assert.equal(await page.locator("#required").innerText(),"$0.00m");
    await page.fill("#shift","101");
    assert.match(await page.locator("#answer").innerText(),/within 100/);
    assert.deepEqual(errors,[]);
    console.log("Checked", ...totals, "outreach and partner years plus", count, "scenario-years, FX calculations, three buyer programmes and two viewports");
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode=1; });
