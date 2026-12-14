import unittest
from itertools import product

from . import DESIGN, accounts, coverage
from .__main__ import crossover, paths
from .constraints import IQD, desalination, fiscal, workshop
from .economy import transition


class National(unittest.TestCase):
    def test_cash_eligibility_and_expiry(self):
        rows = accounts()
        self.assertEqual(len(rows), 375)
        for future in DESIGN["national"]["futures"]:
            for year in range(2027, 2052):
                for plan in ("broad", "employees"):
                    self.assertEqual(rows[future, plan, year]["cash"], 0)
                if year > 2042:
                    self.assertEqual(rows[future, "contract", year]["cash"], 0)
        self.assertGreater(rows["central", "contract", 2042]["cash"], 0)
        self.assertGreater(rows["central", "employees", 2051]["share"], 0)
        key = ("central", "purchase", 2051)
        self.assertAlmostEqual(rows[key]["distribution"], 22.49402, places=4)
        self.assertAlmostEqual(accounts(0)[key]["covered"], rows[key]["cash"])
        self.assertAlmostEqual(rows[key]["covered"], 0.1140754, places=6)

    def test_services_and_money_never_cover_the_same_need_twice(self):
        self.assertEqual(coverage(100, 70, 50), dict(direct=0.7, cash=0.3, covered=1))
        self.assertEqual(coverage(100, 130, 50)["cash"], 0)
        with self.assertRaises(ValueError):
            coverage(0, 100, 0)


class ConstantOutput(unittest.TestCase):
    def test_hours_cash_and_capital_across_the_entire_design(self):
        p = DESIGN["economy"]
        for r in paths():
            self.assertAlmostEqual(
                sum(r[k] for k in ("required_h", "shorter_h", "redeployed_h", "lost_h")),
                p["workers"] * p["annual_hours"],
            )
            self.assertAlmostEqual(
                r["resident_open"] * r["renewal"] + r["budget"],
                r["public_buy"] + r["public_orders"] + r["public_unspent"],
            )
            self.assertAlmostEqual(
                r["public_buy"] + r["member_buy"] + r["private_buy"], r["renewal"]
            )
            self.assertLessEqual(r["contribution"], p["payroll_limit"] * r["payroll"] + 1e-7)
            self.assertAlmostEqual(
                r["resident_dividend"] + r["member_return"] + r["private_return"], r["profit"]
            )
            self.assertAlmostEqual(
                r["commercial_orders"] + r["public_orders"],
                r["payroll"] + r["inputs"] + r["profit"] + r["renewal"],
            )
            self.assertAlmostEqual(r["sales"] / r["price"], p["bundles"])
            self.assertLessEqual(r["covered"], 1)
            if r["compression"]:
                self.assertEqual(r["profit"], 0)
                self.assertEqual(r["covered"], r["direct"])

    def test_funded_replacement_and_opening_rights(self):
        for key, target in (("private", 0.1), ("mixed", 0.4), ("shared", 0.7)):
            for r in transition(key, "cuts", 0.8, 800000):
                expected = target + (0.2 - target) * 0.92 ** r["year"]
                self.assertAlmostEqual(r["resident"], expected)
                self.assertAlmostEqual(r["resident_dividend"], r["resident_open"] * r["profit"])
        unfunded = list(transition("shared", "cuts", 0.8, 0))[-1]
        self.assertAlmostEqual(unfunded["resident"], 0.2)
        coop = list(transition("coop", "cuts", 1, 800000))[-1]
        self.assertEqual(coop["member"], 0)

    def test_hours_released_do_not_imply_freedom(self):
        keep, move, cut = (
            next(transition("mixed", response, 0.6, 800000))
            for response in ("time", "redeploy", "cuts")
        )
        self.assertEqual(keep["required_h"], 640000)
        self.assertEqual(keep["shorter_h"], move["redeployed_h"])
        self.assertEqual(keep["payroll"], move["payroll"])
        self.assertEqual(cut["payroll"], 3200000)
        self.assertEqual(cut["shorter_h"], 0)

    def test_service_priority_and_ranking_reversal(self):
        shared = list(transition("shared", "combined", 0.8, 800000))
        reserve = list(transition("shared", "combined", 0.8, 800000, floor=0.2))
        self.assertGreater(reserve[0]["direct"], shared[0]["direct"])
        self.assertLess(reserve[-1]["resident"], shared[-1]["resident"])
        self.assertEqual(reserve[-1]["years_below_floor"], 0)
        short = list(transition("shared", "combined", 0.8, 100000, floor=0.2))
        self.assertEqual(short[-1]["years_below_floor"], 25)
        self.assertTrue(all(r["public_buy"] == 0 for r in short))
        private = list(transition("private", "combined", 0.8, 800000))
        self.assertLess(shared[0]["covered"], private[0]["covered"])
        self.assertGreater(shared[-1]["covered"], private[-1]["covered"])
        history = crossover(
            {
                "shared": [r["covered"] for r in shared],
                "private": [r["covered"] for r in private],
            }
        )
        self.assertEqual((history["annual"], history["cumulative"]), (6, 12))
        no_profit = [
            list(transition(k, "combined", 0.8, 800000, 1))[-1] for k in ("private", "shared")
        ]
        self.assertGreater(no_profit[0]["covered"], no_profit[1]["covered"])


class Constraints(unittest.TestCase):
    def test_samawah_orders_and_dollar_shortage(self):
        results = workshop()
        fields = ("exports", "domestic", "imports", "served", "public_iqd", "surplus_iqd")
        self.assertEqual(
            tuple(results["commercial"][k] for k in fields),
            (400, 600, 166, 766, 363480000, 128000000),
        )
        self.assertEqual(
            tuple(results["reserved"][k] for k in fields), (200, 800, 0, 800, 312000000, 76000000)
        )
        self.assertEqual(results["adaptive"], results["reserved"])
        scarce = workshop(0)
        self.assertEqual(scarce["adaptive"]["exports"], 300)
        self.assertEqual(scarce["adaptive"]["served"], 700)
        self.assertLess(scarce["reserved"]["served"], scarce["commercial"]["served"])

    def test_samawah_budget_and_import_conservation(self):
        for fx, price, parts, replacement in product(
            range(0, 100001, 5000), (400, 500, 650), (100, 150, 200), (400, 600, 800)
        ):
            rows = workshop(fx, price, parts, replacement)
            for r in rows.values():
                local_output = r["exports"] + r["domestic"]
                self.assertLessEqual(local_output, 1000)
                self.assertLessEqual(r["served"], 800)
                self.assertLessEqual(r["public_iqd"], 390000000)
                self.assertEqual(
                    r["public_iqd"], (r["domestic"] * 300 + r["imports"] * replacement) * IQD
                )
                self.assertEqual(
                    fx + r["exports"] * price,
                    local_output * parts + r["imports"] * replacement + r["usd_left"],
                )
                self.assertGreaterEqual(r["usd_left"], 0)
                self.assertGreaterEqual(rows["adaptive"]["served"], r["served"])

    def test_distinct_fiscal_and_energy_constraints(self):
        self.assertAlmostEqual(fiscal(0.2)["loss_trillion"], 21.6824524)
        self.assertAlmostEqual(fiscal(0.2)["investment_ratio"], 0.982696, places=6)
        full = desalination(1000000, 2)
        self.assertAlmostEqual(full["required_twh"], 1.47825)
        self.assertAlmostEqual(full["delivered_mm3"], 279.225)
        self.assertAlmostEqual(desalination(1000000, 0.45)["delivered_mm3"], 85)
        self.assertEqual(desalination(1000000, 0)["delivered_mm3"], 0)
