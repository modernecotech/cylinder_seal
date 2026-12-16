// Optional browser regression for the generated offline national comparison.
// Run with Playwright and Chromium available to Node.
"use strict";
const { pathToFileURL } = require("node:url");
const { resolve } = require("node:path");
const { chromium } = require("playwright"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME_PATH, headless: true });
  try {
    const p = await b.newPage(),
      errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    const directory = resolve(__dirname, "../national/output/iraq");
    await p.goto(pathToFileURL(resolve(directory, "create.html")).href);

    let test = await p.evaluate(() => {
      let n = 0,
        failed = 0,
        app = 0;
      for (let leads of [0, 80, 180, 600])
        for (let wins of [0, 4, 16, 50])
          for (let renew of [0, 10, 75, 100])
            for (let abroad of [0, 15, 40, 60])
              for (let save of [0, 10, 50, 100]) {
                let z = run({ leads, wins, renew, abroad, save });
                n++;
                let prev = 0,
                  retained = 0,
                  total = -100000,
                  stages = 0;
                for (let [i, r] of z.entries()) {
                  let renewed = (prev * renew) / 100,
                    active = Math.min(400, renewed + (leads * wins) / 100),
                    sales = active * (3000 + (stages ? 720 : 0) + (stages > 1 ? 495 : 0)),
                    profit =
                      sales * (1 - abroad / 100) -
                      leads * 100 -
                      18000 -
                      active * (700 + (stages ? 340 : 0) + (stages > 1 ? 110 : 0));
                  retained += Math.min(profit, (profit * save) / 100);
                  let dev = stages === 0 ? 45000 : stages === 1 ? 75000 : Infinity;
                  if (i === 7 || dev > retained) dev = 0;
                  else stages++;
                  total += profit - dev;
                  retained -= dev;
                  prev = active;
                  for (let [k, v] of Object.entries({
                    gross: sales,
                    renew: renewed,
                    active,
                    profit,
                    total,
                    dev,
                    reserve: retained,
                    gap: Math.max(0, -retained),
                  }))
                    if (!(Math.abs(r[k] - v) < 1e-6))
                      throw Error(JSON.stringify({ k, v, r, leads, wins, renew, abroad, save }));
                  if (retained < 0 && i !== z.length - 1) throw Error("late stop");
                }
                if (retained < 0) failed++;
                else if (z.length !== 8) throw Error("early stop");
                if (stages === 2) app++;
              }
      return {
        n,
        failed,
        app,
        base: run({ leads: 180, wins: 16, renew: 75, abroad: 15, save: 50 }).at(-1),
      };
    });
    assert.equal(test.n, 1024);
    assert.equal(Math.round(test.base.total), 867998);
    for (let width of [1280, 800, 375, 320]) {
      await p.setViewportSize({ width, height: 930 });
      for (let id of ["routes", "income", "atlas", "org", "model", "national"]) {
        await p.locator("nav [data-tab=" + id + "]").click();
        assert(await p.locator("#" + id).isVisible());
        if (id === "routes") {
          if (width <= 750) await p.selectOption("#routeSel", "river");
          else await p.click("#list [data-route=river]");
          assert.match(await p.innerText("#detail"), /River Lines/);
          await p.click("#detail [data-route=play]");
          assert.equal(await p.inputValue("#routeSel"), "play");
        }
        if (id === "income") {
          await p.click("#reset");
          assert.equal(await p.locator("#incomeOut tr").count(), 9);
          await p.click("#weak");
          assert.equal(await p.inputValue("#renew"), "10");
          await p.click("#stop");
          assert.equal(await p.inputValue("#save"), "0");
          await p.fill("#wins", "0");
          assert.equal(await p.locator("#incomeOut tbody tr").count(), 1);
          await p.click("#reset");
        }
        if (id === "atlas") {
          await p.selectOption("#kind", "Activity");
          assert.equal(await p.locator("#find details").count(), 14);
          await p.selectOption("#kind", "Material");
          assert.equal(await p.locator("#find details").count(), 75);
          await p.fill("#query", "silica");
          assert(await p.locator("#find details").count());
          await p.fill("#query", "");
        }
        if (id === "model") await p.locator("#model summary").first().click();
        if (id === "national") {
          await p.selectOption("#comparison", "failed");
          await p.selectOption("#comparison", "creation");
        }
        let over = await p.evaluate(() => [
          document.documentElement.scrollWidth,
          ...Array.from(document.querySelectorAll(".numbers b,.box,.controls label,.card,.side"), (a) =>
            a.scrollWidth > a.clientWidth + 2 ? [a.className, a.scrollWidth, a.clientWidth] : null,
          ).filter(Boolean),
        ]);
        assert.deepEqual(over, [width], id + " overflow at " + width);
      }
    }
    await p.selectOption("#comparison", "failed");
    assert.match(await p.innerText("#portfolio"), /\$108,000/);
    await p.selectOption("#comparison", "nosave");
    assert.equal(await p.locator("#portfolio .pilot").count(), 3);
    assert.doesNotMatch(await p.innerText("#portfolio"), /invested in/);
    await p.selectOption("#comparison", "creation");
    await p.fill("#through", "2032");
    assert.match(await p.innerText("#portfolio"), /\$45,000 invested in 2032/);
    await p.fill("#through", "2050");
    assert.match(await p.innerText("#portfolio"), /29 open studies/);
    const [d] = await Promise.all([p.waitForEvent("download"), p.click("#pilotTerms")]);
    const params = JSON.parse(require("node:fs").readFileSync(await d.path()));
    assert.deepEqual(params, { population: "fall1", ventures: {} });
    await p.click("nav button[data-tab=income]");
    await p.fill("#wins", "20");
    const [sport] = await Promise.all([p.waitForEvent("download"), p.click("#sportTerms")]);
    assert.deepEqual(JSON.parse(require("node:fs").readFileSync(await sport.path())).ventures, {
      teams: ["river"],
      leads: 180,
      wins: 20,
      renew: 75,
      abroad: 15,
      save: 50,
    });
    await p.goto(pathToFileURL(resolve(directory, "index.html")).href, { timeout: 60000 });
    async function checkInputs(key = "basketFirst", file = "transition-terms.json") {
      assert.equal(await p.inputValue("#economicCase"), key);
      const [download] = await Promise.all([p.waitForEvent("download"), p.click("#downloadInputs")]);
      const { readFileSync } = require("node:fs");
      const expected = JSON.parse(readFileSync(resolve(__dirname, "../docs/data", file)));
      assert.deepEqual(JSON.parse(readFileSync(await download.path())), expected);
    }
    await checkInputs();
    await p.waitForSelector("#journey .selected");
    assert.match(await p.innerText("#journey .selected"), /Basket first/i);
    await p.click('#development button[data-growth="physicalProvision"]');
    await checkInputs("physicalProvision", "iraq-provision-terms.json");
    assert.match(await p.innerText("#basis"), /59\.7% of estimated care delivered/);
    assert.match(await p.innerText("#journey .selected"), /73,455\.78/);
    await p.click('#development button[data-growth="serviceEquipment"]');
    await checkInputs("serviceEquipment", "iraq-service-equipment-terms.json");
    assert.match(await p.innerText("#journey .selected"), /73,579\.83/);
    assert(await p.locator("#toolReport").isVisible());
    assert.match(await p.innerText("#toolBids"), /6\.35bn/);
    assert.match(await p.innerText("#toolOutcome"), /2\.69bn/);
    assert.match(await p.innerText("#careBasis"), /100\.0%/);
    await p.fill("#lifeYear", "2027");
    assert.match(await p.innerText("#toolBids"), /Iraqi awards\s+\$0\.00bn/);
    await p.fill("#lifeYear", "2050");
    await p.click('#journey [data-growth="sharedProsperity"]');
    assert(await p.locator("#toolReport").isHidden());
    assert.match(await p.innerText("#growthRate"), /10\.54%/);
    assert.match(await p.innerText("#projectCosts"), /441\.03bn/);
    assert.match(await p.innerText("#journey .selected"), /14,062\.62/);
    await p.click('#journey [data-growth="makeBuild"]');
    assert.match(await p.innerText("#growthRate"), /13\.38%/);
    assert.match(await p.innerText("#procurementCases .selected"), /2,185\.12bn/);
    for (const width of [320, 390, 800, 1280]) {
      await p.setViewportSize({ width, height: 910 });
      await p.click('#growthCases [data-growth="autonomy"]');
      assert.match(await p.innerText("#growthRate"), /10\.64%/);
      assert.match(await p.innerText("#gridPower"), /119\.95 GW/);
      assert.equal(await p.locator("#workDetail tr").count(), 12);
      assert.equal(await p.locator("#families option").count(), 12);
      await p.selectOption("#families", "learning");
      assert.ok((await p.locator("#services tr").count()) > 0);
      await p.click('#growthCases [data-growth="allTasks"]');
      assert.match(await p.innerText("#growthRate"), /10\.67%/);
      assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), width);
      await p.fill("#lifeYear", "2027");
      assert.match(await p.innerText("#gridPower"), /43\.88 GW/);
      await p.fill("#lifeYear", "2050");
      await p.click('#creditCases [data-credit="hybrid"]');
      assert.equal(await p.locator("#creditCases tr").count(), 12);
      assert.match(await p.innerText("#creditCases .selected"), /64\.51bn/);
      assert.equal(await p.locator("#cashTrend polyline").count(), 2);
      assert.match(await p.innerText("#exposure"), /33/);
      await p.fill("#lifeYear", "2031");
      assert.match(await p.innerText("#fxFlows"), /41\.98bn/);
      assert.match(await p.innerText("#foreignDebt"), /64\.16bn/);
      await p.fill("#lifeYear", "2050");
      await p.click('#procurementCases [data-credit="makeBuild"]');
      assert.match(await p.innerText("#localSupply"), /100\.0%/);
      assert.match(await p.innerText("#residualFX"), /564\.63bn/);
      assert.equal(await p.locator("#procurementCases tr").count(), 4);
      await p.fill("#lifeYear", "2033");
      assert.match(await p.innerText("#localSupply"), /52\.1%/);
      await p.fill("#lifeYear", "2050");
      await p.click('#creditCases [data-credit="oilBridge"]');
      assert.match(await p.innerText("#cashLegend"), /lower oil price/);
      assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), width);
      await p.click('[data-rule="transition"]');
      assert.equal(await p.innerText("#guarantee"), "100,000");
      assert.match(await p.innerText("#prices"), /76,186 IQD/);
      assert.match(await p.innerText("#holders"), /90\.03 tn/);
      assert.match(await p.innerText("#growth"), /28\.15bn/);
      assert.equal(await p.locator("#categories tr").count(), 10);
      await p.click("#basketCase");
      assert.equal(await p.inputValue("#economicCase"), "living");
      assert.equal(await p.innerText("#guarantee"), "173,836");
      assert.match(await p.innerText("#prices"), /126,265 IQD/);
      assert.match(await p.innerText("#shortage"), /culture, outings, sports/);
      assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), width);
      await p.click('#plans [data-invest="competitive"]');
      assert.equal(await p.inputValue("#economicCase"), "competitive");
      assert.match(await p.innerText("#plans .selected"), /442\.98bn/);
      assert.match(await p.innerText("#planStatus"), /Every current order clears/);
      assert.match(await p.innerText("#allocation"), /40%/);
      assert.equal(await p.innerText("#basketCase"), "Test 100,000 IQD orders");
      await p.click('#plans [data-invest="competitiveTight"]');
      assert.match(await p.innerText("#plans .selected"), /58\.7%/);
      assert.match(await p.innerText("#planStatus"), /falls short/);
      assert.match(await p.innerText("#allocation"), /20%/);
      await p.click("#basketCase");
      assert.equal(await p.inputValue("#economicCase"), "transition");
      await p.click('[data-rule="prior"]');
      assert.equal(await p.innerText("#guarantee"), "99,939");
      await p.click('[data-rule="fixed"]');
      assert.equal(await p.innerText("#guarantee"), "48,248");
      assert.match(await p.innerText("#issuer"), /254\.43 tn/);
      await p.click('[data-rule="drawdown"]');
      assert.equal(await p.innerText("#guarantee"), "98,763");
      assert.match(await p.innerText("#issuer"), /45\.65 tn/);
      await p.click('[data-rule="treasury"]');
      assert.equal(await p.innerText("#guarantee"), "10,554");
      await p.selectOption("#economicCase", "transition");
      const before = await p.innerText("#prices");
      await p.click('[data-case="lease"]');
      assert.notEqual(await p.innerText("#prices"), before);
      assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), width);
    }
    await p.selectOption("#populationCase", "flat");
    await p.fill("#lifeYear", "2030");
    await p.waitForFunction(() => data.paths["flat/lease"] && document.querySelector("#annual").textContent.includes("2030"));
    const selected = await p.innerText("#guarantee");
    await p.goto(pathToFileURL(resolve(directory, "full.html")).href, { timeout: 60000 });
    await checkInputs();
    await p.selectOption("#economicCase", "physicalProvision");
    await checkInputs("physicalProvision", "iraq-provision-terms.json");
    await p.selectOption("#economicCase", "serviceEquipment");
    await checkInputs("serviceEquipment", "iraq-service-equipment-terms.json");
    await p.selectOption("#populationCase", "flat");
    await p.selectOption("#economicCase", "lease");
    await p.fill("#lifeYear", "2030");
    await p.waitForFunction(text => document.querySelector("#lifeTop").innerText.includes(text),selected);
    await p.selectOption("#populationCase", "fall1");
    await p.selectOption("#economicCase", "transition");
    await p.fill("#lifeYear", "2050");
    await p.waitForFunction(() => document.querySelector("#purchasingPower").innerText.includes("991.929"));
    assert.match(await p.innerText("#purchasingPower"), /991\.929/);
    assert.match(await p.innerText("#householdUses"), /Tooling/);
    for (const width of [320, 390, 800, 1280]) {
      await p.setViewportSize({ width, height: 910 });
      assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), width);
    }
    await p.selectOption("#economicCase", "creation");
    await p.waitForSelector("#offers a");
    assert.match(await p.innerText("#offers"), /New venture receipts/);
    await p.click("#offers a");
    assert(await p.locator("#national").isVisible());

    await p.goto(pathToFileURL(resolve(__dirname, "../docs/iraq-scenarios.html")).href);
    assert.equal(await p.locator("#choice option").count(), 38);
    assert.equal(await p.locator("#matrix button").count(), 12);
    assert.equal(await p.innerText("#chosen"), "Basket first");
    for (const year of [2027, 2032, 2039, 2047, 2050]) {
      await p.fill("#decision-year", String(year));
      assert.equal(await p.innerText("#decision-output"), String(year));
      assert.equal(await p.locator("#reaction tr").count(), 6);
      const explanation = await p.innerText("#diagnosis");
      if (year === 2032) assert.match(explanation, /laboratory/);
      if (year === 2039) assert.match(explanation, /already covers|No funded/);
      if (year === 2047) assert.match(explanation, /freight/);
    }
    for (const width of [320, 390, 800, 1280]) {
      await p.setViewportSize({ width, height: 910 });
      for (const item of ["Shared prosperity", "Plan 054", "Basket first", "Low optional demand"]) {
        await p.selectOption("#choice", { label: item });
        assert.equal(await p.locator("#decisions").isVisible(), !["Shared prosperity", "Plan 054"].includes(item));
        assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), width);
      }
    }
    assert.deepEqual(errors, []);
    console.log(
      test.n +
        " calculator cases, four viewport widths, national scenarios and terms downloads passed.",
    );
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
