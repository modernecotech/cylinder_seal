// Reproduce the donated experiment in isolation. This is a sensitivity audit,
// never an input to Iraq's programme accounts or the physical work test.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const file = path.join(__dirname, "../archive/2026-12-14/Cylinder_Seal_Iraq_2050.html");
const html = fs.readFileSync(file, "utf8");
assert.equal(
  createHash("sha256").update(html).digest("hex"),
  "3e11ead4c1bce4b632a2f32aab08a69427166944c587acf49487b85f3dced1ef",
);
const engine = html.match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const source = { module: {} };
vm.runInNewContext(engine, source, { timeout: 2000 });
const { estimate, preset, propose } = source.module.exports;
const trial = (change) => estimate({ ...preset.build, ...change });
const open = trial({});
const cases = {
  open,
  capped: trial({ open: 0 }),
  unsupported: trial({ channel: 0, service: 0, terms: 0 }),
  ineffective: trial({ uplift: 0 }),
  expanded: trial({ channel: 175, service: 150, terms: 140 }),
  competitor: trial({ reaction: 10 }),
  lessExportInvestment: trial({ exportFund: 35 }),
  moreExportInvestment: trial({ exportFund: 58 }),
  noOrders: trial({ orders: 0 }),
};
const test = (target) =>
  propose(preset.build, [
    {
      name: "Passenger fares",
      target,
      capital: 2.5,
      imports: 40,
      pool: 500,
      share: 4,
      cost: 120,
      gain: 3.5,
      year: 2034,
    },
  ]);
function actual(series) {
  return series.map((r) => [r.y, r.ex, r.net, r.c, r.bank, ...r.detail.flatMap((v) => [v.sold, v.capex])]);
}
assert.deepEqual(actual(open), actual(trial({ sales: 0, plus: 0, gdp: 4000 })));
assert.deepEqual(actual(test(0)), actual(test(20)));
const last = (key) => cases[key].at(-1);
assert.ok(last("expanded").ex > last("open").ex);
assert.equal(last("expanded").vol, last("open").vol);
assert.ok(last("moreExportInvestment").ex > last("lessExportInvestment").ex);
assert.ok(last("moreExportInvestment").vol < last("lessExportInvestment").vol);
assert.ok(last("ineffective").net < last("unsupported").net);
assert.ok(test(0).at(-1).ex < last("open").ex);
console.table(
  Object.entries(cases).map(([caseName, series]) => {
    const r = series.at(-1);
    return {
      caseName,
      firstShortfall: series.find((v) => v.coverage < 0.999999 || v.c < v.floor - 0.00001)?.yr ?? null,
      exports: r.ex.toFixed(2),
      afterCosts: r.net.toFixed(2),
      consumptionMultiple: r.vol.toFixed(2),
      importedTopUp: r.extra.toFixed(2),
      buffer: r.bank.toFixed(2),
    };
  }),
);
