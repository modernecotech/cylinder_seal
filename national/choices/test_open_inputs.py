"""Optional assumptions, true input domains and cash actually paid to households."""

import unittest
from math import fsum

import drivers
from choices import configure, run
from model import Data, simulate


class OpenInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Data()

    def test_suggestions_are_visible_but_do_not_clip_the_run(self):
        catalogue = drivers.catalogue(self.d)
        self.assertEqual(catalogue.keys(), self.d.drivers.keys())
        self.assertEqual(catalogue["heat"]["suggested"], [0.75, 2])
        self.assertIsNone(catalogue["heat"]["maximum"])
        paths = {
            "heat": [[2027, 1], [2029, 2.5]],
            "generation": [[2027, 2]],
            "public_tax": [[2027, 0.75]],
            "credit_limit_m": [[2027, 6500]],
            "migration": [[2027, 0.012]],
            "commissioning": [[2027, 0]],
        }
        flagged = drivers.outside_guidance(self.d, paths)
        self.assertEqual(flagged.keys(), paths.keys())
        self.assertEqual(flagged["heat"]["knots"], [[2029, 2.5]])
        self.assertEqual(drivers.schedule(self.d, paths)[2028]["heat"], 1.75)
        case = run(self.d, "coordinated", paths=paths)
        self.assertEqual(len(case["annual"]), 25)
        self.assertGreater(case["annual"][2]["load"], case["annual"][0]["load"])
        for name, level in (
            ("grid_growth", -1.01),
            ("generation", -1),
            ("public_tax", 1.01),
            ("commissioning", -0.01),
            ("worker_share", True),
            ("worker_share", 1.1),
            ("annual_ceiling_m", catalogue["annual_ceiling_m"]["maximum"] + 1),
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                drivers.schedule(self.d, {name: [[2027, level]]})

    def test_deflation_and_appreciation_reprice_old_principal(self):
        changes = {
            "inflation": -0.02,
            "depreciation": -0.05,
            "infra_m": 25,
            "infra_grant_share": 0,
            "infra_loan_line_m": 100,
        }
        case = run(self.d, "development", changes=changes)
        row = case["funding"][1]
        for source, factor in (
            ("bank", 1 / 0.98),
            ("foreign", 0.95 / 0.98),
            ("infra", 0.95 / 0.98),
        ):
            opening = row[source + "_opening_m"]
            self.assertGreater(opening, 0)
            self.assertAlmostEqual(
                row[source + "_revaluation_m"], opening * (factor - 1)
            )
        for key in ("inflation", "depreciation"):
            for value in (-1, -1.01, True, float("nan")):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    configure(self.d, **{key: value})

    def test_worker_share_allocates_current_cash_once(self):
        path = {"worker_share": [[2027, 0.5], [2029, 1]]}
        case = run(self.d, "retained", paths=path)
        no_share = run(self.d, "retained")
        self.assertGreater(case["funding"][0]["worker_distribution_m"], 0)
        for i, row in enumerate(case["funding"]):
            year = row["year"]
            firm = next(f for f in case["firms"] if f["year"] == year)
            payout = row["worker_distribution_m"]
            eligible = max(0, row["profit_m"] - firm["reinvest"])
            self.assertAlmostEqual(payout, eligible * min(1, 0.5 + 0.25 * i))
            self.assertAlmostEqual(case["annual"][i]["worker"], payout)
            self.assertAlmostEqual(firm["retained_profit"] + payout, row["profit_m"])
            tx = [x for x in case["transactions"] if x["year"] == year]
            posted = fsum(
                x["usd_m"] for x in tx if "employee distribution" in x["item"]
            )
            self.assertAlmostEqual(posted, payout)
            net = fsum(
                x["usd_m"]
                * ((x["recipient"] == "workshop") - (x["payer"] == "workshop"))
                for x in tx
            )
            self.assertAlmostEqual(net, row["closing_cash_m"] - row["prior_cash_m"])
        self.assertAlmostEqual(
            no_share["funding"][0]["closing_cash_m"],
            case["funding"][0]["closing_cash_m"] + case["annual"][0]["worker"],
        )

    def test_debt_and_reinvestment_precede_worker_payout(self):
        case = run(self.d, "development", paths={"worker_share": [[2027, 1]]})
        second = case["funding"][1]
        self.assertGreater(second["profit_m"], 0)
        self.assertGreater(second["foreign_paid_m"] + second["bank_paid_m"], 0)
        self.assertEqual(second["worker_distribution_m"], 0)
        for row in case["funding"]:
            if row["overdue_m"] or row["equity_cure_m"]:
                self.assertEqual(row["worker_distribution_m"], 0)

    def test_windfall_clears_debt_before_depositing_surplus(self):
        case = run(self.d, paths={"oil": [[2027, 1.4]]})
        months = case["monthly"]
        self.assertEqual(months[-1]["debt_m"], 0)
        self.assertTrue(all(m["gross_borrowing_m"] >= 0 for m in months))
        deposits = fsum(
            x["usd_m"]
            for x in case["transactions"]
            if x["item"] == "contingency deposit"
        )
        self.assertGreater(deposits, 0)
        self.assertAlmostEqual(
            months[-1]["contingency_m"], self.d.p["cash_buffer_m"] + deposits
        )

    def test_extra_visitors_compete_for_capacity(self):
        case = simulate(
            self.d,
            "People & culture",
            "Renewal first",
            paths={"visitors": [[2027, 3]], "commissioning": [[2027, 0]]},
        )
        firms = [r for r in case["firms"] if r["id"] == "tourism"]
        self.assertEqual(firms[0]["visitor_nights"], 0)
        self.assertGreater(firms[1]["visitor_nights"], 0)
        for row in firms:
            self.assertLessEqual(row["visitor_nights"], row["delivered"] + 1e-7)
