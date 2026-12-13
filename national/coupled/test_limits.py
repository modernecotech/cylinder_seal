"""Consequences of changing inputs, beyond ledger closure."""

import unittest
from copy import deepcopy
from math import fsum

from coupled.base import common, settings
from coupled.search import designs
from coupled.simulation import simulate


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = common("central")
        cls.reference = simulate(cls.env, settings("reference"))["annual"]

    def annual(self, case="linked", **change):
        return simulate(self.env, settings(case, change))["annual"]

    def test_zero_resource_stops_output(self):
        for field in (
            "water_share",
            "power_share",
            "capacity",
            "qualified",
            "condition",
            "contractible",
        ):
            with self.subTest(field=field):
                rows = self.annual(**{field: 0})
                self.assertFalse(
                    any(
                        r["capital_m"] or r["units"] or r["food_t"] or r["care_h"]
                        for r in rows
                    )
                )
                if field in ("water_share", "power_share"):
                    self.assertFalse(any(r["automation_h"] for r in rows))
                    self.assertLessEqual(
                        rows[-1]["service_pct"], self.reference[-1]["service_pct"]
                    )
        self.assertFalse(any(r["capital_m"] for r in self.annual(utilisation=1)))

    def test_material_retirement_quality_and_stock(self):
        prev = 0
        rows = self.annual()
        for r in rows:
            self.assertAlmostEqual(
                prev + r["steel_t"] - r["scrapped_t"], r["steel_stock_t"]
            )
            prev = r["steel_stock_t"]
            self.assertAlmostEqual(
                r["scrapped_t"], r["rejected_t"] + r["substituted_t"]
            )
            self.assertLessEqual(
                r["substituted_t"], r["scrapped_t"] * 0.55 * 0.7 * 0.75 + 1e-7
            )
        self.assertTrue(any(r["substituted_t"] > 0 for r in rows))
        self.assertFalse(
            any(r["substituted_t"] for r in self.annual(processing_yield=0))
        )

    def test_project_currency_is_available_before_the_purchase(self):
        env = deepcopy(self.env)
        env.years = env.years[:1]
        env.years[0]["fx_room"] = 0

        def first(share):
            return simulate(env, settings("baghdad", {"loan_share": share}))["annual"][
                0
            ]

        self.assertEqual(first(0)["capital_m"], 0)
        self.assertGreater(first(0.26)["capital_m"], 0)
        self.assertAlmostEqual(first(0.26)["input_m"], first(0.26)["draw_m"])

    def test_tax_loss_displaces_funded_orders(self):
        first = self.annual("baghdad")[0]
        self.assertLess(first["tax_m"], 0)
        self.assertAlmostEqual(
            first["redirected_m"] + first["draw_m"] + first["tax_m"], first["spend_m"]
        )
        self.assertEqual(round(first["fiscal_gap_m"], 6), 0)

    def test_same_budget_reversals(self):
        def changes(**opts):
            rows = self.annual("expansion", **opts)
            return rows[-1]["secure_h"] - rows[0]["secure_h"], fsum(
                r["change_va_m"] for r in rows
            )

        gain, output = changes()
        self.assertGreater(gain, 0)
        self.assertGreater(output, 0)
        self.assertLess(changes(efficiency=0.65)[0], 0)
        self.assertLess(changes(power_share=0.003)[0], 0)
        self.assertLess(changes(legacy_yield=0.12)[1], 0)

    def test_unambiguous_plan(self):
        self.assertEqual(len(designs()), 384)
        self.assertEqual(settings(changes={"budget_m": 50000})["budget_m"], 50000)
        for field, value in [
            ("unknown", 1),
            ("start", 2027.5),
            ("capacity", -1),
            ("credit_m", float("nan")),
            ("term", 0),
            ("basket", 0),
            ("ownership", 1.1),
            ("budget_path", {"02027": 0}),
            ("starts", {"Erbil": 2030}),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                settings(changes={field: value})
