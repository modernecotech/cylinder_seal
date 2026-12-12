"""Matched FX experiments and integrated service, resource and payment checks."""

import unittest
from collections import Counter
from math import fsum

from choices import run
from model import Data


class Currency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Data()

    def case(self, **changes):
        return run(self.base, "fx_owner", changes=changes)

    def test_identical_opening_reserves_and_different_purchase_finance(self):
        held = self.case()
        bid = held["applications"][0]
        self.assertEqual(
            (bid["cause"], bid["detail"], bid["delivered_m"]),
            ("policy", "reserve floor", 0),
        )
        direct = self.case(foreign_share=1, equity_m=0)
        b = direct["funding"][0]
        self.assertAlmostEqual(b["opening_reserves_m"], 22000)
        self.assertAlmostEqual(b["expansion_m"], 55)
        self.assertAlmostEqual(b["foreign_new_m"], 55)
        self.assertAlmostEqual(b["direct_fx_m"], 20.9)
        self.assertEqual(b["national_fx_m"], 0)
        self.assertEqual(b["equity_m"], 0)
        self.assertAlmostEqual(
            fsum(m["project_fx_m"] for m in direct["monthly"][:12]), 55
        )
        self.assertGreater(direct["funding"][1]["foreign_interest_due_m"], 0)
        without = self.case(reserve_floor_m=None)["funding"][0]
        self.assertAlmostEqual(without["national_fx_m"], 20.9)
        self.assertEqual(without["foreign_new_m"], 0)
        empty = self.case(opening_reserves_m=0, reserve_floor_m=None)["applications"][0]
        self.assertEqual(
            (empty["cause"], empty["detail"]), ("finance", "available currency")
        )

    def test_equivalent_partial_awards_have_different_causes(self):
        owner = self.case(held_fx_m=10)
        ceiling = self.case(foreign_share=1, import_cap_m=10)
        for result in [owner, ceiling]:
            b = result["funding"][0]
            self.assertAlmostEqual(b["expansion_m"], 10 / 0.38)
            self.assertAlmostEqual(b["purchase_imports_m"], 10)
            self.assertAlmostEqual(b["national_fx_m"], 0)
        self.assertAlmostEqual(owner["funding"][0]["held_used_m"], 10)
        self.assertAlmostEqual(owner["funding"][0]["held_close_m"], 0)
        self.assertAlmostEqual(owner["funding"][0]["equity_m"], 10 / 0.38)
        self.assertEqual(ceiling["applications"][0]["detail"], "import allocation")
        self.assertEqual(owner["applications"][0]["detail"], "reserve floor")
        self.assertAlmostEqual(ceiling["funding"][0]["foreign_new_m"], 10 / 0.38)
        self.assertAlmostEqual(ceiling["funding"][0]["held_used_m"], 0)
        with self.assertRaises(ValueError):
            self.case(held_fx_m=161)

    def test_three_currency_sources_and_no_early_loan_credit(self):
        r = self.case(foreign_share=0.1, held_fx_m=2, opening_reserves_m=22005)
        first = r["funding"][0]
        self.assertAlmostEqual(first["expansion_m"], 25)
        self.assertAlmostEqual(first["national_fx_m"], 5)
        self.assertAlmostEqual(first["held_used_m"], 2)
        self.assertAlmostEqual(first["direct_fx_m"], 2.5)
        for i, x in enumerate(r["funding"]):
            self.assertAlmostEqual(
                x["purchase_imports_m"],
                x["direct_fx_m"] + x["national_fx_m"] + x["held_used_m"],
            )
            self.assertLessEqual(x["direct_fx_m"], x["foreign_new_m"] + 1e-8)
            self.assertAlmostEqual(
                x["held_open_m"],
                x["held_close_m"] + x["held_used_m"] + x["held_converted_m"],
            )
            self.assertAlmostEqual(
                x["held_close_m"], r["monthly"][i * 12 + 11]["project_currency_close_m"]
            )
        for changes in (
            {"foreign_line_m": 0},
            {"import_cap_m": 0},
            {"working_cash_m": 0},
        ):
            none = self.case(foreign_share=1, **changes)["funding"][0]
            self.assertAlmostEqual(none["foreign_new_m"], 0)
        tiny = self.case(foreign_share=1, foreign_line_m=8)["funding"][0]
        self.assertAlmostEqual(tiny["expansion_m"], 8)
        self.assertAlmostEqual(tiny["direct_fx_m"], 8 * 0.38)

    def test_chain_full_year_reconstruction(self):
        r = run(self.base, "chain")
        net = Counter()
        for x in r["transactions"]:
            net[x["year"], x["recipient"]] += x["usd_m"]
            net[x["year"], x["payer"]] -= x["usd_m"]
        for i, b in enumerate(r["funding"]):
            sellers = r["chain"][4 * i : 4 * i + 4]
            self.assertEqual(len(sellers), 4)
            months = r["monthly"][i * 12 : i * 12 + 12]
            for x in sellers:
                self.assertAlmostEqual(
                    x["cash_close_m"] - x["cash_open_m"], net[x["year"], x["id"]]
                )
            self.assertAlmostEqual(
                fsum(m["chain_gwh"] for m in months), b["chain_power_gwh"]
            )
            self.assertAlmostEqual(
                fsum(m["chain_water_mm3"] for m in months), b["chain_water_mm3"]
            )
            self.assertAlmostEqual(
                fsum(x["sales_m"] - x["purchases_m"] for x in sellers),
                b["chain_sales_m"],
            )
            self.assertAlmostEqual(
                b["chain_feed_t"] - b["chain_waste_t"], b["chain_stock_change_t"]
            )
            self.assertAlmostEqual(b["chain_tax_m"], r["annual"][i]["programme_tax_m"])
            self.assertAlmostEqual(b["chain_imports_m"], b["national_fx_m"])
            self.assertAlmostEqual(
                b["chain_jobs"],
                fsum(x["chain_jobs"] for x in r["regions"] if x["year"] == b["year"]),
            )
        self.assertGreater(fsum(x["chain_reprocessed_t"] for x in r["funding"]), 0)
        self.assertGreater(r["funding"][8]["chain_capital_m"], 0)

    def test_chain_has_no_unfunded_service(self):
        for changes, paths, reason in [
            ({"processor_equity_m": 0}, {}, None),
            ({"import_cap_m": 0}, {}, "import allocation"),
            (
                {"opening_reserves_m": 22000, "reserve_floor_m": 22000},
                {},
                "reserve floor",
            ),
            ({}, {"port_capacity_t": [[2027, 0]]}, "port capacity"),
            ({}, {"abstraction_cap_km3": [[2027, 10]]}, "water_mm3"),
            ({}, {"grid_loss": [[2027, 0.98]]}, "power_gwh"),
        ]:
            r = run(self.base, "chain", changes=changes, paths=paths)
            if reason:
                self.assertEqual(r["chain"][0]["constraint"], reason)
            self.assertEqual(r["funding"][0]["chain_capital_m"], 0)
            self.assertEqual(r["funding"][0]["chain_sales_m"], 0)
            self.assertEqual(r["funding"][0]["chain_jobs"], 0)
