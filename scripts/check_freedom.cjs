const { chromium } = require("playwright"),
  { pathToFileURL } = require("node:url"),
  assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1300, height: 960 } }),
      errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    await page.goto(pathToFileURL(__dirname + "/../docs/iraq-freedom.html").href);
    assert.equal(await page.locator("#tabs button").count(), 13);
    assert.equal(await page.locator("#industry option").count(), 60);
    assert.equal(await page.locator("#caseB option").count(), 48);
    assert.equal(await page.locator("#view").inputValue(), "Everyday life");
    assert.match(await page.locator("#comparison").innerText(), /Medicine.*\s+Unknown\s+Unknown/);
    assert.equal(await page.locator("#proofYear option").count(), 23);
    assert.match(await page.locator("#proofStop").innerText(), /718.840/);
    await page.selectOption("#proofYear", "2029");
    assert.match(await page.locator("#proof").innerText(), /42,442.54\s+0.00/);
    await page.locator("#tabs button").last().click();
    assert.match(await page.locator("#comparison").innerText(), /71.93\s+64.49/);
    await page.locator("#access summary").click();
    const counts = page.locator("#accessInputs input");
    const result = page.locator("#accessResult");
    await counts.first().fill("100");
    assert.match(await result.innerText(), /unknown/);
    for (let i = 1; i <= 10; i++) await counts.nth(i).fill("95");
    assert.match(await result.innerText(), /50.00% to 95.00%/);
    await counts.last().fill("80");
    assert.match(await result.innerText(), /80.00%/);
    await counts.last().fill("96");
    assert.match(await result.innerText(), /conflicts/);
    await counts.last().fill("");
    await counts.nth(2).fill("");
    assert.match(await result.innerText(), / 0.00% to 95.00%/);
    await counts.nth(2).fill("120");
    assert.match(await result.innerText(), /exceeds/);
    for (const size of [1300, 375, 320]) {
      await page.setViewportSize({ width: size, height: 870 });
      const tested = await page.evaluate(() => {
        let count = 0;
        function common() {
          if (document.body.scrollWidth > window.innerWidth + 1)
            throw Error(
              "Overflow " +
                innerWidth +
                " " +
                [...document.querySelectorAll("body *")]
                  .filter((x) => x.getBoundingClientRect().right > innerWidth + 1)
                  .map((x) => x.id + " " + x.className + " " + x.textContent.slice(0, 20))
                  .slice(0, 4),
            );
          if (/undefined|NaN|Infinity/.test(document.body.innerText)) throw Error("invalid text");
        }
        for (const btn of document.querySelectorAll("#tabs button")) {
          btn.click();
          for (let y = 2027; y <= 2050; y++) {
            const s = document.querySelector("#year");
            s.value = y;
            s.dispatchEvent(new Event("input"));
            common();
            if (document.querySelector("#chosen").innerText !== String(y)) throw Error("wrong year");
            count++;
          }
          document.querySelector("#jump").click();
          common();
        }
        const s = document.querySelector("#caseB");
        for (const option of s.options) {
          s.value = option.value;
          s.dispatchEvent(new Event("change"));
          common();
          if (
            document.querySelector("#plot").hidden !==
            [
              "No documented orders",
              "Documented delivery and commissioning",
              "Four fifths from opening",
              "Earlier AI with four fifths from opening",
            ].includes(s.value)
          )
            throw Error("stop");
        }
        document.querySelector("#tabs button").click();
        for (const b of document.querySelectorAll("#ideasList button")) {
          b.click();
          common();
          document.querySelector("#connect").click();
          common();
        }
        const p = document.querySelector("#industry");
        for (const option of p.options) {
          p.value = option.value;
          p.dispatchEvent(new Event("change"));
          common();
        }
        for (const option of document.querySelector("#view").options) {
          const v = document.querySelector("#view");
          v.value = option.value;
          v.dispatchEvent(new Event("change"));
          common();
        }
        document.getElementById("bids").closest("details").open = true;
        common();
        return count;
      });
      console.log(size, tested);
    }
    await page.selectOption("#trialYear", "2027");
    await page.locator("#bids input").nth(2).fill("200000");
    await page.locator("#bids input").nth(4).fill("500000");
    await page.locator("#bids input").nth(5).fill("20000");
    assert.match(await page.locator("#quotes").innerText(), /700,000.000/);
    assert.equal(await page.locator("#quotes tr").count(), 17);
    await page.locator("#bids input").nth(1).fill("-1");
    assert.match(await page.locator("#message").innerText(), /non-negative/);
    assert.equal(await page.locator("#quotes tr").count(), 0);
    await page.locator("#clear").click();
    assert.match(await page.locator("#message").innerText(), /No trial quote/);
    await page.selectOption("#caseA", "Four fifths from opening");
    await page.selectOption("#caseB", "No documented orders");
    assert.match(await page.locator("#stopped").innerText(), /719.287.*715.078/);
    assert.equal(await page.locator("#comparison tr").count(), 0);
    await page.locator("#retry").click();
    await page.locator("#tabs button").nth(10).click();
    await page.selectOption("#view", "Work and time");
    assert.match(await page.locator("#comparison").innerText(), /100.0\s+80.0/);
    await page.locator("#tabs button").nth(6).click();
    assert.equal(await page.locator("#year").inputValue(), "2046");
    assert.match(await page.locator("#graphs").innerText(), /643.38/);
    await page.locator("#compare").scrollIntoViewIfNeeded();
    await page.evaluate(() => document.getElementById("compare").scrollIntoView());
    await page.selectOption("#caseB", "No documented orders");
    assert.match(await page.locator("#stopped").innerText(), /715.078/);
    await page.locator("#tabs button").nth(7).click();
    assert.match(await page.locator("#graphs").innerText(), /146.49/);
    await page.locator("#ideasList button").nth(9).click();
    const [file] = await Promise.all([page.waitForEvent("download"), page.locator("#save").click()]);
    assert.equal(file.suggestedFilename(), "Cylinder-Seal-Proposal-10.txt");
    assert.match(require("node:fs").readFileSync(await file.path(), "utf8"), /spoilage/);
    assert.deepEqual(errors, []);
    console.log("ok");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
