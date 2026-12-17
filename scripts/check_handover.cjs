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
      assert.match(await page.locator("#meta").innerText(), /Nineveh/);
      assert.equal(await page.locator("polyline").count(), 3);
      if (process.env.PREVIEW) await page.screenshot({path:path.join(process.env.PREVIEW,"worker-"+width+".png")});
    }
    await page.selectOption("#person","remote");
    await page.focus("#month");
    await page.keyboard.press("Home");
    assert.equal(await page.isDisabled("#prev"), true);
    assert.match(await page.locator("#date").innerText(),/Jan 2027/);
    await page.click("#next");
    assert.match(await page.locator("#wallet").innerText(),/546,000/);
    assert.match(await page.locator("#fx").innerText(),/1,980\.00/);
    await page.selectOption("#person","student");
    assert.match(await page.locator("#work").innerText(), /outside domestic payroll/);
    await page.focus("#month");
    await page.keyboard.press("End");
    assert.equal(await page.isDisabled("#next"), true);
    assert.match(await page.locator("#date").innerText(), /Dec 2050/);
    const rows = await page.evaluate(() => {
      let count=0;
      const select=document.getElementById("person"), slider=document.getElementById("month");
      for (const option of select.options) {
        select.value=option.value;
        for (let m=0;m<=Number(slider.max);m++) {
          slider.value=m;
          slider.dispatchEvent(new Event("input"));
          if (/NaN|undefined|Infinity/.test(document.querySelector("main").textContent)) throw Error(option.value+" "+m);
          count++;
        }
      }
      return count;
    });
    assert.equal(rows,2880);
    assert.deepEqual(errors,[]);
    console.log(rows,"resident months, offline at 390 and 1280 px");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error);process.exitCode=1; });
