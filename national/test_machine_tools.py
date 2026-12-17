"""Replay the full national account and independently disturb individual invoices."""

import unittest
from math import fsum

from iraq.life import machine_terms, replay
from iraq.life.machine_tools import verify, TOOLS, MACHINES, validate, terms
from iraq.life.security import assess
from iraq.life.settlement import Policy


class Toolmaking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = machine_terms()
        cls.run_data = replay(**cls.t)
        cls.records = cls.run_data["programme_machine_tools"]

    def test_tools_must_be_made_and_commissioned_before_use(self):
        self.assertEqual(len(self.records), 24 * len(MACHINES))
        self.assertEqual(len(self.run_data["programme_regional_provision"]), 288 * 18)
        lines = [r for r in self.records if r["line"] == TOOLS.name]
        first = next(r for r in lines if r["delivered_bn"])
        self.assertGreater(first["import_capacity_bn"], 0)
        self.assertFalse(first["made_on_iraqi_tools_bn"])
        reuse = next(r for r in lines if r["made_on_iraqi_tools_bn"])
        self.assertGreater(reuse["year"], first["year"])
        self.assertTrue(any(r["tool_local_bn"] and r["year"] < reuse["year"] for r in lines))
        self.assertGreater(fsum(r["retired_bn"] for r in lines), 0)
        self.assertTrue(assess(self.run_data)["covered"])

    def test_invoice_origin_resource_and_age_reconciliation(self):
        p = Policy(**self.t["policy"])
        data = self.run_data
        for field in (
            "tool_h",
            "tool_fx_bn",
            "independent_next_bn",
            "available_bn",
            "retired_bn",
            "drive_local_bn",
            "made_on_iraqi_tools_bn",
            "power_gwh",
            "water_mm3",
            "forecast_bn",
        ):
            rows = self.records.copy()
            rows[-2] = rows[-2] | {field: rows[-2][field] + 100}
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(
                    p,
                    self.t["changes"]["kit"] / 100,
                    data["national"][1:],
                    data["programme_domestic_bids"],
                    data["programme_monthly"],
                    rows,
                )

    def test_imported_tools_can_build_other_machines(self):
        t = machine_terms()
        t["policy"]["machine_tools"]["procurement"] = "import"
        data = replay(**t)
        shops = data["programme_machine_tools"]
        self.assertTrue(all(r["tool_local_bn"] == r["made_on_iraqi_tools_bn"] == 0 for r in shops))
        self.assertGreater(fsum(r["delivered_bn"] for r in shops), 0)
        self.assertGreater(fsum(r["tool_import_bn"] for r in shops), 0)
        self.assertNotAlmostEqual(
            data["national"][-1]["imports_bn"], self.run_data["national"][-1]["imports_bn"]
        )

    def test_faster_progress_food_order_and_actual_shortage(self):
        t = machine_terms()
        p = t["policy"]
        p["technology_progress"].update(
            ai={"2027": "extensive", "2032": "near"}, robotics={"2027": "extensive", "2037": "near"}
        )
        p["protect_quantities"] = False
        earlier = assess(replay(**t))
        self.assertEqual(earlier["first_goods_short"], "2050-01")
        self.assertEqual(earlier["financial_short_months"], 0)
        p["protect_quantities"] = True
        self.assertTrue(assess(replay(**t))["covered"])
        p["basket_stock"] = {"2050-01": {"Food and eating at home": 0}}
        constrained = assess(replay(**t))
        self.assertFalse(constrained["covered"])
        self.assertEqual(constrained["first_goods_short"], "2050-01")

    def test_invalid_tool_bills(self):
        for change in (
            dict(procurement="auto"),
            dict(machining=0),
            dict(priority=1),
            dict(anticipate=None),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(terms() | change)
