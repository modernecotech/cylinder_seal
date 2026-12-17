// Offline browser checks with Playwright and Chromium.
"use strict";
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
  try {
    const page = await browser.newPage({offline: true});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(pathToFileURL(path.join(__dirname, "../docs/iraq-worker-transition.html")).href);
    for (const width of [390,1280]) {
      await page.setViewportSize({width,height:900});
      assert.equal(await page.evaluate(() => document.body.scrollWidth), width);
      assert.match(await page.locator("#meta").innerText(), /48,846,066/);
      assert.equal(await page.locator("polyline").count(), 3);
      if (process.env.PREVIEW) await page.screenshot({path:path.join(process.env.PREVIEW,"worker-"+width+".png")});
    }
    await page.focus("#month");
    await page.keyboard.press("Home");
    assert.equal(await page.isDisabled("#prev"), true);
    assert.match(await page.locator("#provision").innerText(), /National provision\s+Gap/);
    assert.match(await page.locator("#date").innerText(),/Jan 2027/);
    await page.click("#next");
    assert.match(await page.locator("#date").innerText(),/Feb 2027/);
    await page.focus("#month");
    await page.keyboard.press("End");
    assert.equal(await page.isDisabled("#next"), true);
    assert.match(await page.locator("#date").innerText(), /Dec 2050/);
    assert.match(await page.locator("#meta").innerText(), /71,928,750/);
    assert.match(await page.locator("#work").innerText(), /13[.]04 million FTE including 4[.]70 million additional care FTE/);
    assert.match(await page.locator("#work").innerText(), /97[.]1% of baseline task hours saved/);
    assert.match(await page.locator("#goods").innerText(), /525,691/);
    assert.match(await page.locator("#households").innerText(), /Lower income/);
    assert.match(await page.locator("#households").innerText(), /71[.]93/);
    assert.match(await page.locator("#ages").innerText(), /19,708,478/);
    assert.match(await page.locator("#fund").innerText(), /Claims paid\s+[-−]?0[.]00/);
    assert.match(await page.locator("#provision").innerText(), /National provision\s+Met/);
    assert.match(await page.locator("#care").innerText(), /100[.]00%/);
    assert.match(await page.locator("#access").innerText(), /unverified/);
    assert.match(await page.locator("#hiring").innerText(), /2,752[.]81/);
    assert.match(await page.locator("#surplus").innerText(), /29,085[.]47/);
    assert.match(await page.locator("#fx").innerText(),/16,711[.]20/);
    assert.match(await page.locator("#places").innerText(), /Nineveh/);
    const rows = await page.evaluate(() => {
      const slider=document.getElementById("month");
      let count=0;
      for (let m=0;m<=Number(slider.max);m++) {
        slider.value=m;
        slider.dispatchEvent(new Event("input"));
        const table=document.querySelector("#places");
        if(document.querySelector("#households").rows.length!==6 || document.body.scrollWidth>window.innerWidth || table.rows.length!==20 || /NaN|undefined|Infinity/.test(document.querySelector("main").textContent)) throw Error(m);
        count+=table.rows.length-2;
      }
      return count;
    });
    assert.equal(rows,5184);
    assert.deepEqual(errors,[]);
    console.log(rows,"governorate months, offline at 390 and 1280 px");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error);process.exitCode=1; });
