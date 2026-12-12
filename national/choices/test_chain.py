"""Counterexamples for the PET order, maintenance and finance rules."""

import itertools
import unittest
from collections import Counter
from math import fsum

from choices.chain import Chain

RULE = {
    "chain_scale": 1,
    "chain_demand": 1,
    "chain_quality": 0.8,
    "processor_equity_m": 2.5,
}
SLOTS = {
    "power_gwh": 3,
    "water_mm3": 1,
    "technicians": 1000,
    "wage_usd": 8700,
    "tax_rate": 0.15,
    "feed_t": 9500,
    "capital_fx_m": 10,
    "frozen": False,
}


class PetChain(unittest.TestCase):
    def test_plant_cannot_spend_future_sales_or_borrow_other_owners_cash(self):
        for key in ("processor_equity_m", "chain_quality", "chain_demand"):
            chain = Chain(RULE | {key: 0})
            r = chain.step(2027, **SLOTS)
            self.assertEqual(len(r["firms"]), 4)
            self.assertFalse(r["payments"])
            self.assertEqual(r["capital_m"] + r["shade_m2"] + r["jobs"], 0)
        chain = Chain(RULE)
        first = chain.step(2027, **SLOTS)
        self.assertEqual(first["firms"][1]["constraint"], "pet_processing cash")
        self.assertAlmostEqual(first["firms"][1]["equity_m"], 2.5)
        self.assertGreater(chain.step(2028, **SLOTS)["shade_m2"], first["shade_m2"])

    def test_each_first_purchase_needs_resources_and_whole_kit(self):
        for key, value in (
            ("frozen", True),
            ("power_gwh", 0),
            ("water_mm3", 0),
            ("feed_t", 0),
            ("technicians", 0),
            ("capital_fx_m", 3.04),
        ):
            chain = Chain(RULE)
            closed = chain.step(2027, **(SLOTS | {key: value}))
            self.assertEqual(
                closed["active_m2"] + closed["wages_m"] + closed["imports_m"], 0
            )
            self.assertFalse(closed["payments"])
            restarted = chain.step(2028, **SLOTS)
            self.assertAlmostEqual(restarted["imports_m"], 3.05)
            self.assertGreater(restarted["shade_m2"], 0)

    def test_intermediate_orders_cancel_and_accounts_reconcile(self):
        chain = Chain(RULE)
        original = chain.equity.copy()
        balances = Counter()
        stock = 0
        for y in range(2027, 2052):
            row = chain.step(y, **SLOTS)
            suppliers = row["firms"]
            self.assertEqual(len({s["owner"] for s in suppliers}), 4)
            self.assertAlmostEqual(row["sales_m"], suppliers[-1]["sales_m"])
            self.assertAlmostEqual(row["capital_m"], 5 if (y - 2027) % 8 == 0 else 0)
            self.assertAlmostEqual(row["jobs"] * 8700 / 1e6, row["wages_m"])
            self.assertEqual(len({x[0] for x in row["payments"]}), len(row["payments"]))
            net = Counter()
            for _, payer, recipient, m in row["payments"]:
                net[payer] -= m
                net[recipient] += m
            self.assertAlmostEqual(net["central"], row["tax_m"])
            self.assertAlmostEqual(net["households"], row["wages_m"])
            balances.update(net)
            self.assertAlmostEqual(
                balances["shade retirement fund"], row["retirement_m"]
            )
            for firm in suppliers:
                self.assertAlmostEqual(balances[firm["id"]], firm["cash_close_m"])
                self.assertAlmostEqual(
                    original[firm["id"]] + balances[firm["owner"]], firm["uncalled_m"]
                )
                self.assertGreaterEqual(firm["cash_close_m"], 0)
            for seller, buyer in itertools.pairwise(suppliers):
                self.assertAlmostEqual(seller["sales_m"], buyer["purchases_m"])
                self.assertAlmostEqual(
                    seller["output_quantity"], buyer["input_quantity"]
                )
            stock += row["feed_t"] - row["waste_t"]
            self.assertAlmostEqual(stock, row["installed_stock_t"])
            self.assertAlmostEqual(
                row["stock_change_t"], row["feed_t"] - row["waste_t"]
            )
            if y > 2032:
                self.assertGreater(row["reprocessed_t"], 0)
                self.assertLessEqual(row["reprocessed_t"], row["retired_t"])
        self.assertGreater(fsum(chain.cash.values()), 0)

    def test_maintenance_stops_during_an_outage_and_uses_limited_water_first(self):
        chain = Chain(RULE)
        first = chain.step(2027, **SLOTS)
        outage = chain.step(2028, **(SLOTS | {"power_gwh": 0}))
        self.assertAlmostEqual(outage["unserved_m2"], first["active_m2"])
        self.assertEqual(outage["active_m2"] + outage["jobs"] + outage["sales_m"], 0)
        partial = chain.step(2029, **(SLOTS | {"water_mm3": 0.001}))
        self.assertAlmostEqual(partial["maintenance_m2"], 125000)
        self.assertAlmostEqual(partial["water_mm3"], 0.001)
        self.assertAlmostEqual(partial["shade_m2"], 0)
        self.assertGreater(partial["unserved_m2"], 0)

    def test_quality_and_retirement_depend_on_physical_use(self):
        good = Chain(RULE)
        poor = Chain(RULE | {"chain_quality": 0.4})
        a = good.step(2027, **SLOTS)
        b = poor.step(2027, **SLOTS)
        self.assertLess(b["shade_m2"], a["shade_m2"])
        self.assertGreater(b["waste_t"], a["waste_t"])
        for year in range(2028, 2034):
            retired = good.step(year, **(SLOTS | {"power_gwh": 0}))
        self.assertAlmostEqual(retired["reprocessed_t"], 0)
        self.assertAlmostEqual(retired["retired_t"], retired["waste_t"])
        self.assertAlmostEqual(
            retired["installed_stock_t"] + retired["retirement_m"], 0
        )
        self.assertGreater(retired["payments"][0][-1], 0)

    def test_unfunded_equipment_renewal_pauses_new_orders_only(self):
        chain = Chain(RULE)
        for year in range(2027, 2035):
            chain.step(year, **SLOTS)
        gap = chain.step(2035, **(SLOTS | {"capital_fx_m": 0}))
        self.assertEqual(gap["shade_m2"] + gap["capital_m"], 0)
        self.assertGreater(gap["maintenance_m2"], 0)
        self.assertEqual(gap["firms"][0]["constraint"], "equipment currency")
        resumed = chain.step(2036, **SLOTS)
        self.assertGreater(resumed["shade_m2"], 0)
        self.assertAlmostEqual(resumed["imports_m"], 3.05)
        self.assertTrue(
            all(r["retained_used_m"] >= r["capital_m"] for r in resumed["firms"])
        )
