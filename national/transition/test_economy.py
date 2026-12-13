"""Release checks from dated orders to realised income, funded care and time."""

import unittest
from math import fsum
from transition.pathway import run
from transition.config import LABELS, configuration
from transition.pinned.settlement import same_production
from transition.public import PHYSICAL


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = run(research="learning", trace=True)
        cls.fund = cls.base["annual"]
        cls.trouble = run("overlap", research="learning", trace=True)

    def test_same_production_different_recipients(self):
        cases = {
            k: run(owner=k, research="learning")["annual"] for k in LABELS["policies"]
        }
        for years in cases.values():
            same_production(self.fund, years, PHYSICAL)
            for base, r in zip(self.fund, years, strict=True):
                for key in (
                    "lost_income_m",
                    "tax_m",
                    "contribution_m",
                    "change_va_m",
                    "reserve_m",
                    "work_mh",
                    "salaries_m",
                    "pensions_m",
                ):
                    self.assertAlmostEqual(base[key], r[key], places=5)
        p = cases["private"][-1]
        s = cases["services"][-1]
        self.assertGreater(s["low_secure_h"], p["low_secure_h"])
        self.assertGreater(p["owner_secure_h"], s["owner_secure_h"])
        self.assertEqual(p["dividend_m"], 0)
        self.assertAlmostEqual(s["dividend_m"] + s["benefit_m"], p["profit_m"])
        self.assertAlmostEqual(cases["cooperative"][-1]["cooperative_m"], p["profit_m"])

    def test_months_hours_areas_and_cash(self):
        for case in [self.base, self.trouble]:
            self.assertEqual(len(case["months"]), 300)
            self.assertEqual(len(case["areas"]), 450)
            opening = arrears = 0.0
            for i, n in enumerate(case["annual"]):
                self.assertAlmostEqual(n["reserve_start_m"], opening)
                self.assertAlmostEqual(
                    opening + n["lost_income_m"],
                    sum(
                        n[k]
                        for k in (
                            "compensation_m",
                            "dividend_m",
                            "benefit_m",
                            "profit_m",
                            "cooperative_m",
                            "rebate_m",
                            "incremental_tax_m",
                            "reserve_m",
                        )
                    ),
                )
                opening = n["reserve_m"]
                arrears += n["automation_m"] - n["fee_m"] - n["reserve_used_m"]
                self.assertAlmostEqual(arrears, n["unrecovered_m"])
                if arrears > 1e-5:
                    self.assertAlmostEqual(n["dividend_m"], 0)
                self.assertAlmostEqual(
                    n["change_va_m"],
                    n["contribution_m"] + n["tax_m"] + n["firm_change_m"],
                )
                places = case["areas"][18 * i : 18 * i + 18]
                for k in (
                    "contribution_m",
                    "power_gwh",
                    "water_mm3",
                    "background_saved_h",
                    "dividend_m",
                    "compensation_m",
                    "worker_h",
                    "automation_h",
                ):
                    self.assertAlmostEqual(fsum(r[k] for r in places), n[k], places=4)
                for r in places:
                    for g in r["groups"]:
                        self.assertAlmostEqual(
                            168,
                            77
                            + sum(
                                g[k]
                                for k in (
                                    "paid_h",
                                    "idle_h",
                                    "travel_h",
                                    "forced_h",
                                    "chosen_care_h",
                                    "learning_h",
                                    "creative_h",
                                    "unpaid_h",
                                    "other_free_h",
                                )
                            ),
                        )
                        self.assertAlmostEqual(
                            g["care_gap_h"]
                            + g["service_care_h"]
                            + g["forced_h"]
                            + g["chosen_care_h"],
                            g["care_need_h"],
                        )
                        self.assertLessEqual(g["secure_h"], g["free_h"])
                for m in case["months"][12 * i : 12 * i + 12]:
                    self.assertLess(m["pressure_m"], 1e-6)
                    self.assertAlmostEqual(
                        m["incumbent_served_gwh"]
                        + m["new_generation_gwh"]
                        + m["power_added_gwh"],
                        m["existing_served_gwh"]
                        + m["pilot_and_service_gwh"]
                        + m["spill_gwh"]
                        + m["curtailed_new_gwh"],
                    )
                    self.assertAlmostEqual(
                        m["existing_water_mm3"] + m["pilot_and_service_mm3"],
                        m["total_withdrawal_mm3"],
                    )

    def test_funded_task_scope_including_physical_work(self):
        self.assertEqual(self.fund[0]["automated_pct"], 0)
        self.assertGreater(self.fund[-1]["automated_pct"], 95)
        for key in ("operating", "training", "service", "build", "background"):
            self.assertGreater(
                max(row["automation"]["rates"][key] for row in self.base["bids"]), 0.8
            )
        for change in (
            {"automation_m": 0},
            {"power_share": 0},
            {"tasks": {"potential": 0}},
        ):
            self.assertEqual(
                max(r["automated_pct"] for r in run(changes=change)["annual"]), 0
            )
        modest = run(level="modest")["annual"][-1]
        self.assertGreater(modest["paid_h"], self.fund[-1]["paid_h"])
        self.assertLess(
            self.trouble["annual"][-1]["automated_pct"], modest["automated_pct"]
        )
        self.assertGreater(sum(a["retired_h"] for a in self.fund), 0)
        self.assertGreater(self.trouble["annual"][-1]["old_arrears_m"], 0)

    def test_protection_has_a_payer(self):
        earlier = run(research="learning", changes={"protect_first": 1})["annual"]
        self.assertGreater(self.fund[1]["compensation_gap_m"], 7000)
        self.assertLess(sum(x["compensation_gap_m"] for x in earlier), 1e-6)
        self.assertGreater(earlier[1]["unrecovered_m"], 8000)
        self.assertLess(earlier[-1]["unrecovered_m"], 1e-6)
        stressed = run("embargo", research="learning", changes={"protect_first": 1})[
            "annual"
        ]
        self.assertGreater(stressed[-1]["unrecovered_m"], 0)
        self.assertGreater(sum(r["compensation_gap_m"] for r in stressed), 0)

    def test_innovation_cannot_buy_an_order_or_know_a_shock(self):
        cheap = run("cheap")["annual"]
        normal = run()["annual"]
        self.assertEqual(cheap[:4], normal[:4])
        self.assertTrue(any(n["cell_ready"] for n in cheap))
        self.assertEqual(sum(n["cell_orders_mwh"] for n in cheap), 0)
        self.assertGreater(sum(n["cell_orders_mwh"] for n in normal), 0)
        for mode in ["failure", "stagnant"]:
            self.assertFalse(any(n["cell_ready"] for n in run(research=mode)["annual"]))

    def test_time_choice_only(self):
        free = run(research="learning", changes={"choice": 1})["annual"]
        same_production(free, self.fund, PHYSICAL)
        self.assertEqual(free[-1]["idle_h"], 0)
        self.assertGreater(free[-1]["free_h"], self.fund[-1]["free_h"])
        self.assertEqual(free[-1]["essential_pct"], self.fund[-1]["essential_pct"])

    def test_no_double_claim_or_unrecognised_option(self):
        for changes in [
            {"tax": 2},
            {"local": 1},
            {"study": 0.99},
            {"typo": 12},
            {"hold": 0.5},
            {"overlap": 0.5},
            {"credit_m": float("nan")},
            {"tasks": {"potential": 1.01}},
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                configuration(changes=changes)
