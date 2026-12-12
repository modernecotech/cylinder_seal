"""Behavioural controls use the production model, with no cached outcomes."""

import unittest
from math import fsum

from choices import configure, run
from choices.compare import TESTS, replay
from drivers import schedule
from model import Data


class Choices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Data()

    def test_reference_is_opt_in_and_rail_counted_once(self):
        r = run(self.data)
        self.assertEqual(len(r["monthly"]), 300)
        self.assertFalse(r.get("applications"))
        self.assertAlmostEqual(
            fsum(x["rail"] for x in r["annual"]),
            self.data.rail["installed_planning_usd_m"],
        )
        self.assertTrue(all(x["ceiling"] == x["private_m"] == 0 for x in r["annual"]))
        self.assertGreater(r["annual"][0]["survey_difference_m"], 0)
        rule = configure(self.data).p["choice"]
        for key in (
            "credit_cap_m",
            "sovereign_cap_m",
            "import_cap_m",
            "access_hold",
            "wage_hold",
        ):
            self.assertIsNone(rule[key])
        self.assertFalse(rule["arrears_hold"] or rule["survey_feedback"])
        self.assertNotIn("choice", self.data.p)

    def test_actual_reallocation_bound_and_validation(self):
        configure(self.data, public_m=6000)
        self.assertEqual(
            schedule(self.data, {"annual_ceiling_m": [[2027, 6000]]})[2030][
                "annual_ceiling_m"
            ],
            6000,
        )
        for bad in (
            {"public_m": self.data.g["investment"]},
            {"equity_m": float("nan")},
            {"years_to_repay": 0},
            {"bank_share": 0.9, "foreign_share": 0.2},
            {"debt_first": 1},
            {"access_hold": 1.1},
            {"unknown": 0},
        ):
            with self.assertRaises(ValueError):
                configure(self.data, **bad)
        with self.assertRaises(ValueError):
            schedule(
                self.data, {"annual_ceiling_m": [[2027, self.data.g["investment"]]]}
            )

    def test_hold_replay_same_opening_funds(self):
        result = replay(self.data)
        for rule, gap in ((0.50, 702), (0.47, 0), ("off", 0)):
            rows = [v for v in result if v["threshold"] == rule]
            first = next(v for v in rows if v["year"] == 2039)
            self.assertAlmostEqual(first["opening_fund_m"], 819)
            self.assertLess(first["prior_access"], 0.5)
            self.assertAlmostEqual(fsum(x["gap_m"] for x in rows), gap)

    def test_rejection_classes_and_driver_paths(self):
        for changes, paths, kind in [
            ({"equity_m": 0}, {}, "finance"),
            ({"demand": 0}, {}, "economics"),
            ({}, {"technicians": [[2027, 0]]}, "resources"),
            ({}, {"grid_loss": [[2027, 0.98]]}, "resources"),
            ({}, {"fx_cap_m": [[2027, 0]]}, "policy"),
            ({}, {"credit_limit_m": [[2027, 0]]}, "policy"),
        ]:
            r = run(self.data, "retained", changes=changes, paths=paths)
            self.assertTrue(
                all(
                    x["cause"] == kind and x["delivered_m"] == 0
                    for x in r["applications"]
                ),
                r["applications"][0],
            )
            self.assertFalse(
                any(x["service_jobs"] or x["sales_m"] for x in r["funding"])
            )

    def test_after_tax_screen(self):
        r = run(
            self.data,
            "retained",
            paths={"performance": [[2027, 0.55]], "public_tax": [[2027, 0.50]]},
        )
        first = r["applications"][0]
        self.assertLess(first["expected_unit_margin"], 0)
        self.assertEqual(first["detail"], "negative workshop margin")
        self.assertEqual(first["delivered_m"], 0)

    def test_arrears_veto_and_independent_renewal(self):
        def stress(veto, cash):
            r = run(
                self.data,
                "retained",
                changes={"arrears_hold": veto, "working_cash_m": cash},
                paths=TESTS["conditions"]["stress"],
            )
            return r["funding"], fsum(x["expansion_m"] for x in r["funding"])

        funded, open_amount = stress(False, 50)
        held, held_amount = stress(True, 50)
        self.assertGreater(open_amount, held_amount)
        self.assertAlmostEqual(funded[10]["renewal_spent_m"], 55)
        self.assertAlmostEqual(held[10]["renewal_spent_m"], 0)
        self.assertTrue(all(x["working_close_m"] <= 50 for x in funded))
        self.assertAlmostEqual(stress(False, None)[1], stress(True, None)[1])

    def test_debt_first_without_callable_equity(self):
        r = run(
            self.data,
            "development",
            changes={"debt_first": True, "callable_equity": False, "years_to_repay": 2},
        )
        second = r["funding"][1]
        self.assertGreater(second["prior_cash_m"], 0)
        self.assertGreater(second["equity_m"], 0)
        self.assertAlmostEqual(second["retained_used_m"], 0)
        self.assertAlmostEqual(second["overdue_m"], 0)
        self.assertTrue(all(x["equity_cure_m"] == 0 for x in r["funding"]))

    def test_loan_stocks_and_no_free_equity(self):
        r = run(
            self.data,
            "development",
            changes={
                "bank_share": 0.7,
                "foreign_share": 0.3,
                "equity_m": 0,
                "depreciation": 0.12,
            },
        )
        self.assertAlmostEqual(r["funding"][0]["expansion_m"], 55)
        for x in r["funding"]:
            self.assertAlmostEqual(x["equity_m"] + x["equity_cure_m"], 0)
            for k, share in (("bank", 0.7), ("foreign", 0.3)):
                self.assertAlmostEqual(x[k + "_new_m"], share * x["expansion_m"])
                self.assertAlmostEqual(
                    x[k + "_closing_m"],
                    sum(
                        x[k + "_" + f + "_m"]
                        for f in ("opening", "revaluation", "new", "interest_due")
                    )
                    - x[k + "_interest_m"]
                    - x[k + "_paid_m"],
                )
        self.assertGreater(r["funding"][1]["foreign_revaluation_m"], 0)

    def test_prior_income_only_and_repayment_tradeoff(self):
        rows = run(self.data, "coordinated")["funding"]
        self.assertGreater(fsum(x["earmark_used_m"] for x in rows), 0)
        for x in rows:
            self.assertLessEqual(x["retained_used_m"], x["prior_cash_m"] + 1e-8)
            self.assertLessEqual(x["earmark_used_m"], x["prior_tax_m"] + 1e-8)
            self.assertAlmostEqual(
                x["closing_tax_m"],
                x["prior_tax_m"] + x["tax_saved_m"] - x["earmark_used_m"],
            )
        a = run(self.data, "development")
        b = run(self.data, "development", changes={"debt_first": True})
        self.assertGreater(a["funding"][-1]["overdue_m"], b["funding"][-1]["overdue_m"])
        self.assertLess(
            fsum(x["lapsed"] for x in a["annual"]),
            fsum(x["lapsed"] for x in b["annual"]),
        )

    def test_reentry_after_temporary_shutdown(self):
        rows = run(
            self.data,
            "retained",
            paths={"technicians": [[2037, 0], [2046, 0], [2047, 30000]]},
        )["funding"]
        self.assertEqual(rows[19]["sales_m"], 0)
        self.assertGreater(rows[20]["sales_m"], 0)

    def test_renewal_order_is_a_policy(self):
        self.assertFalse(configure(self.data).p["choice"]["renewal_first"])
        protected = run(self.data, "public")
        proportional = run(self.data, "public", changes={"renewal_first": False})
        for row, other in zip(protected["annual"], proportional["annual"], strict=True):
            self.assertEqual(row["ceiling"], other["ceiling"])
        self.assertLess(
            fsum(y["lapsed"] for y in proportional["annual"]),
            fsum(y["lapsed"] for y in protected["annual"]),
        )

    def test_choose_industries_and_year_of_public_entry(self):
        mix = {"repair": 0.6, "solar": 0.4}
        r = run(
            self.data, "retained", paths={"annual_ceiling_m": [[2031, 6000]]}, mix=mix
        )
        self.assertEqual(
            {x["id"] for x in r["applications"]}, {"repair", "solar", "workshop"}
        )
        self.assertEqual(r["annual"][3]["committed"], 0)
        self.assertGreater(r["annual"][4]["committed"], 0)
        self.assertGreater(r["annual"][0]["private_m"], 0)
        self.assertNotIn("workshop", mix)
        for bad in (
            {"bogus": 1},
            {"repair": True},
            {"repair": 0.6},
            {"repair": 1.1, "solar": -0.1},
            {"workshop": 1},
        ):
            with self.assertRaises(ValueError):
                run(self.data, "public", mix=bad)
