// Optional browser check and print export. The national generator only needs Python.
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");
const docs = join(__dirname, "..", "docs");
const src = pathToFileURL(join(docs, "iraq-briefing.html")).href;

async function check(page, lang) {
  await page.goto(src + "?lang=" + lang);
  assert.equal(await page.locator("section").count(), 9);
  assert.equal(await page.locator("#product option").count(), 60);
  assert.equal(await page.locator("html").getAttribute("dir"), lang === "ar" ? "rtl" : "ltr");
  for (const width of [1280, 375, 320]) {
    await page.setViewportSize({ width, height: 920 });
    assert.deepEqual(
      await page.evaluate(() =>
        Array.from(document.querySelectorAll("body,section,.pair,.line,.controls,.grid,table,.stat"))
          .filter((el) => el.scrollWidth > el.clientWidth + 1)
          .map((x) => x.textContent.slice(0, 36)),
      ),
      [],
    );
  }
  if (process.argv.includes("--pdf")) {
    await page.pdf({
      path: join(docs, "iraq-briefing-" + lang + ".pdf"),
      printBackground: true,
      preferCSSPageSize: true,
      tagged: true,
    });
  }
  const changed = await page.evaluate(() => {
    const element = (id) => document.getElementById(id);
    const change = (id, value, event = "input") => {
      element(id).value = value;
      element(id).dispatchEvent(new Event(event, { bubbles: true }));
    };
    let count = 0;
    for (const opt of element("case").options) {
      change("case", opt.value, "change");
      for (let y = 2027; y <= 2050; y++) {
        change("year", y);
        if (
          [...document.querySelectorAll(".chapter")].some(
            (x) => !x.textContent.includes(String(y)) || !x.textContent.includes(opt.textContent),
          )
        )
          throw Error("Scenario label diverged");
        if (/NaN|undefined|Infinity/.test(document.body.textContent)) throw Error("Invalid value");
        if (document.body.scrollWidth > innerWidth) throw Error("Narrow screen overflow");
        count++;
      }
    }
    return count;
  });
  assert.equal(changed, 312);
  const sizes = await page.evaluate(async () =>
    Promise.all(
      ["annual", "products"].map(async (id) => {
        const text = await (await fetch(document.getElementById(id).href)).text();
        return text.trimEnd().split("\r\n").length - 1;
      }),
    ),
  );
  assert.deepEqual(sizes, [312, 312 * 60]);
  await page.selectOption("#case", "allThree");
  assert.match(await page.locator("#s9").textContent(), /713\.169/);
  assert.match(await page.locator("#s9").textContent(), /123,783/);
  await page.locator("#s1 [data-year='2028']").click();
  assert.equal((await page.locator("#s3 .grid .miss").count()) >= 12, true);
  await page.locator("#s1 [data-year='2050']").click();
  await page.selectOption("#case", "base");
  await page.selectOption("#product", "12");
  assert.match(await page.locator("#detail").innerText(), /463\./);
  await page.selectOption("#product", "0");
  assert.match(await page.locator("#detail").innerText(), /0\.000/);
  await page.locator("#s1 [data-year='2027']").click();
  assert.equal(await page.inputValue("#year"), "2027");
  await page.locator("#s3 [data-year='2050']").click();
  const controls = async (id, value) =>
    page.locator("#" + id).evaluate((el, v) => {
      el.value = v;
      el.dispatchEvent(new Event("input", { bubbles: true }));
    }, value);
  const choice = async () => page.locator("#offers .sum b").textContent();
  const imported = await choice();
  await controls("duty", 20);
  assert.notEqual(await choice(), imported);
  await page.click("#zero");
  assert.equal(await page.inputValue("#duty"), "0");
  assert.notEqual(await choice(), imported);
  await controls("repair", 2);
  assert.equal(await choice(), lang === "ar" ? "عرضان متساويان" : "Equal offers");
  await controls("repair", 48);
  await controls("duty", 100);
  assert.equal(await choice(), lang === "ar" ? "رفض العرضين" : "Decline both");
  assert.match(await page.locator("#calc").textContent(), /57\.84/);
  await controls("parts", 90);
  assert.doesNotMatch(await page.locator("#calc").textContent(), /57\.84/);
  await page.click("[data-route='1']");
  assert.match(await page.locator("#route").textContent(), /Babil|بابل/);
  await page.click("#lang");
  assert.notEqual(await page.locator("html").getAttribute("lang"), lang);
  assert.equal(await page.inputValue("#parts"), "90");
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.route(/^https?:/, (route) => {
      errors.push("Unexpected network request");
      return route.abort();
    });
    for (const lang of ["en", "ar"]) await check(page, lang);
    assert.deepEqual(errors, []);
    console.log("Offline reader passed in both languages, 624 annual views, three widths and both calculators.");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
