// Run scripts/industrial_plan.py, then run this with Playwright and Chromium.
"use strict";
const {pathToFileURL} = require("node:url");
const {resolve} = require("node:path");
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROME_PATH});
  try {
    for (const width of [1280, 390]) {
      const p = await browser.newPage({viewport:{width,height:920}});
      const errors = [];
      p.on("pageerror", e=>errors.push(e.message));
      await p.goto(pathToFileURL(resolve(__dirname,"../national/output/industrial-plan.html")).href);
      const checkWidth = async () => assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await p.waitForSelector("#bars button",{timeout:3000});
      assert.equal(await p.locator("#bars button").count(),24);
      assert.match(await p.innerText("#budget"),/41.77/);
      await checkWidth();
      if(process.env.PLAN_PREVIEW) await p.screenshot({path:resolve(process.env.PLAN_PREVIEW,"plan"+width+".png")});
      await p.click('[data-year="2050"]');
      assert.match(await p.innerText("#share"),/100.0%/);
      await checkWidth();
      await p.selectOption("#year","2031");
      await p.click('[data-tab="launch"]');
      assert.equal(await p.locator("#lots details").count(),10);
      assert.match(await p.innerText("#launchMsg"),/2033/);
      await checkWidth();
      await p.click('[data-tab="lines"]');
      await p.selectOption("#group","Launch factories");
      await p.fill("#query","food processing");
      assert.equal(await p.locator("#invoices tbody tr").count(),1);
      const promise=p.waitForEvent("download",{timeout:5000});
      await p.click("#downloadLines");
      const file=await promise;
      assert.equal(file.suggestedFilename(),"iraq-projects-2031.csv");
      const csv=fs.readFileSync(await file.path(),"utf8");
      assert.match(csv,/Food processing and cold chain/);
      assert.equal(csv.trim().split(/\r?\n/).length,2);
      await checkWidth();
      await p.click('[data-tab="markets"]');
      assert.equal(await p.locator("#marketTable tbody tr").count(),14);
      await checkWidth();
      await p.click('[data-tab="services"]');
      assert.equal(await p.locator("#serviceTable tbody tr").count(),94);
      await p.selectOption("#family","care");
      assert.match(await p.innerText("#serviceTable"),/Companionship at home/);
      await checkWidth();
      await p.click('[data-tab="exports"]');
      await p.selectOption("#year","2027");
      assert(await p.isDisabled("#downloadExports"));
      await p.selectOption("#year","2050");
      assert.match(await p.innerText("#exportTable"),/Industrial machinery/);
      await checkWidth();
      assert.deepEqual(errors,[]);
      await p.close();
    }
    console.log("All six views, year selection, filters and project downloads passed at 1280px and 390px.");
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
