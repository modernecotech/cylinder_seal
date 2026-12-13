"""Counterfactuals, dated settlements and no advance knowledge of future changes."""

import unittest
from math import fsum

from adaptive.integration import simulate
from adaptive.scenarios import common, path, policy
from adaptive.search import designs


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.offer = simulate(common("breakthrough"), policy("adaptive"), trace=True)
        cls.trade = simulate(common("embargo"), policy("adaptive"), trace=True)

    def test_only_current_offers(self):
        late = self.offer["annual"]
        not_here = simulate(common("missed"), policy("adaptive"))["annual"]
        early = simulate(common("early"), policy("adaptive"))["annual"]
        self.assertEqual(late[:17], not_here[:17])
        self.assertEqual(late[:7], early[:7])
        self.assertGreater(late[5]["oil_m"], late[6]["oil_m"])
        self.assertFalse(any(r["firm_mw"] for r in not_here))
        for rows, date in ((late, 2048), (early, 2038)):
            self.assertEqual(next(r["year"] for r in rows if r["firm_mw"] > 0), date)
            self.assertTrue(any(r["firm_mw"] and r["grid_mw"] for r in rows))
        wait = simulate(common("missed"), policy("wait"))["annual"]
        self.assertFalse(any(r["supply_gwh"] for r in wait))
        self.assertGreater(not_here[-1]["secure_h"], wait[-1]["secure_h"])

    def test_months_places_and_retirement(self):
        for result in (self.offer, self.trade):
            self.assertEqual((len(result["months"]), len(result["areas"])), (300, 450))
            balance = 0
            for i, r in enumerate(result["annual"]):
                months = result["months"][12 * i : 12 * i + 12]
                areas = result["areas"][18 * i : 18 * i + 18]
                for field in (
                    "redirected_m",
                    "va_m",
                    "household_purchases_m",
                    "water_short_mm3",
                ):
                    self.assertAlmostEqual(
                        r[field], fsum(m[field] for m in months), places=5
                    )
                for field in (
                    "power_gwh",
                    "capital_m",
                    "worker_h",
                    "fund_m",
                    "retired_m",
                    "contribution_m",
                    "displaced_m",
                    "equipment_margin_m",
                    "renewal_m",
                    "tax_m",
                    "next_upkeep_m",
                ):
                    self.assertAlmostEqual(
                        r[field], fsum(a.get(field, 0) for a in areas), places=5
                    )
                balance += r["deposit_m"] - r["retired_m"]
                self.assertAlmostEqual(balance, r["fund_m"], places=5)
                bid = result["bids"][i]
                self.assertGreaterEqual(
                    r["fund_m"] + 1e-6,
                    bid["power"]["closure_m"] + bid["equipment"]["disposal_fund_m"],
                )
                self.assertAlmostEqual(
                    r["unmet_gwh"], fsum(m["interrupted_gwh"] for m in months), places=5
                )
                self.assertAlmostEqual(
                    r["reused_mm3"],
                    fsum(m["reuse_mm3"] + m["excess_mm3"] for m in months),
                    places=5,
                )
                self.assertAlmostEqual(
                    r["supply_gwh"], r["delivered_gwh"] + r["surplus_gwh"]
                )
                for m in months:
                    self.assertAlmostEqual(
                        m["incumbent_short_mm3"] + r["diverted_mm3"] / 12,
                        m["water_short_mm3"] + m["reuse_mm3"],
                    )
                    self.assertAlmostEqual(
                        m["incumbent_served_gwh"]
                        + m["new_generation_gwh"]
                        + m["power_added_gwh"],
                        m["existing_served_gwh"]
                        + m["pilot_and_service_gwh"]
                        + m["curtailed_new_gwh"]
                        + m["spill_gwh"],
                    )
                    self.assertLess(m["pressure_m"], 1e-6)
            tail = result["after"]
            x = result["bids"][-1]
            self.assertAlmostEqual(
                sum(t.get("next_purchase_m", 0) for t in tail["pilots"])
                + x["power"]["renewal_m"]
                + x["equipment"]["renewal_m"],
                result["annual"][-1]["renewal_m"],
            )

    def test_early_import_efficiency_and_later_loss(self):
        normal = simulate(common("normal"), policy("adaptive"))["annual"]
        restricted = self.trade["annual"]
        self.assertEqual(normal[:7], restricted[:7])
        self.assertGreater(normal[7]["delivery_pct"], restricted[7]["delivery_pct"])
        raw = simulate(common("embargo"), policy("imports"))["annual"]
        self.assertGreater(
            sum(r["delivery_pct"] for r in restricted),
            sum(r["delivery_pct"] for r in raw),
        )
        self.assertGreater(
            sum(r["tech_fx_m"] for r in raw), sum(r["tech_fx_m"] for r in restricted)
        )
        self.assertTrue(
            any(r["delivery_pct"] > 0 and not r["options"] for r in restricted)
        )
        self.assertTrue(any(r["shift_m"] > 0 for r in restricted))
        self.assertTrue(all(r["tech_m"] <= 1450.000001 for r in restricted))

    def test_support_requires_cash_and_equipment(self):
        for change in (
            {"budget_m": 0},
            {"equipment_gwh": 0},
            {"equipment_hours": 0},
            {"equipment_mm3": 0},
        ):
            with self.subTest(change=change):
                s = simulate(common("research"), policy("adaptive", change))
                for row in s["annual"]:
                    self.assertEqual(row["delivery_pct"], 0)
                    self.assertEqual(row["failed"], 0)
                    self.assertEqual(row["trials"], 0)
                    self.assertEqual(row["automation_h"], 0)
                    if "budget_m" in change:
                        self.assertEqual(row["tech_m"], 0)
                        self.assertEqual(row["supply_gwh"], 0)

    def test_faster_engineering_is_not_qualification(self):
        def total(world, k):
            return fsum(
                r[k] for r in simulate(common(world), policy("adaptive"))["annual"]
            )

        self.assertLess(total("research", "research_m"), total("normal", "research_m"))
        self.assertGreater(total("failure", "failed"), total("research", "failed"))
        self.assertLess(total("failure", "options"), total("research", "options"))

    def test_sharing_redistributes_without_producing_another_service(self):
        runs = [
            simulate(
                common("embargo"), policy("adaptive", {"ownership": v}), trace=True
            )
            for v in (0, 1)
        ]
        for a, b in zip(runs[0]["annual"], runs[1]["annual"], strict=True):
            for k in (
                "tech_m",
                "input_m",
                "delivery_pct",
                "oil_m",
                "equipment_margin_m",
                "contribution_m",
                "tax_m",
            ):
                self.assertEqual(a[k], b[k])
        low, shared = [
            next(
                r for r in out["areas"] if r["year"] == 2031 and r["area"] == "Baghdad"
            )["groups"]
            for out in runs
        ]
        self.assertGreater(shared[0]["disposable"], low[0]["disposable"])
        self.assertLess(shared[-1]["disposable"], low[-1]["disposable"])

    def test_driver_domains_do_not_restrict_exploration(self):
        self.assertEqual(len(designs()), 240)
        self.assertEqual(path("normal", {"2033": {"ai": 30}})[6]["ai"], 30)
        for change in [
            {"2052": {"ai": 5}},
            {"2044": {"oil": False}},
            {"2039": {"parts": 2}},
            {"2028": {"chip": 1}},
            {"2030": {"ai": 0}},
        ]:
            with self.assertRaises(ValueError):
                path("normal", change)
        for change in (
            {"budget_m": float("nan")},
            {"inventories": 0},
            {"energy": "inherit"},
            {"margin": 2},
            {"programme_first": 1},
        ):
            with self.assertRaises(ValueError):
                policy("adaptive", change)
