"""Census, labour, income, coverage and currency reconciliation for all of Iraq."""

import unittest
from math import fsum

from iraq.life import handover_terms, replay
from iraq.life.handover import LEDGERS, audit, bridge, exchange, production_share, validate
from iraq.life.handover_report import december
from model import table


def national_run(**changes):
    terms = handover_terms()
    terms["policy"]["handover"].update(changes)
    return replay(**terms)


class NationalHandover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenario = national_run()
        cls.rule = handover_terms()["policy"]["handover"]
        cls.book = {
            k.removeprefix("programme_"): v
            for k, v in cls.scenario.items()
            if k.startswith("programme_")
        }

    def test_every_resident_every_month(self):
        areas = {r["area"] for r in table("governorates")}
        self.assertEqual(len(self.book["regional_provision"]), len(areas) * 288)
        for name in LEDGERS:
            self.assertEqual(len(self.book[name]), 288)
        for i, r in enumerate(self.book["resident_provision"]):
            expected = self.scenario["national"][1 + i // 12]["residents_m"] * 1e6
            self.assertAlmostEqual(r["people"], expected, places=5)
            region = self.book["regional_provision"][i * len(areas) : (i + 1) * len(areas)]
            self.assertEqual({g["area"] for g in region}, areas)
            self.assertAlmostEqual(fsum(g["people"] for g in region), expected, places=5)
            self.assertTrue(all(g["common_iqd"] == r["common_iqd"] for g in region))
            self.assertAlmostEqual(r["common_iqd"] * expected / 1.3e9, r["basic_m"] + r["shared_m"])
            self.assertGreater(r["care_m"], 0)
            self.assertEqual(r["physical_access"], "unverified")
        self.assertGreater(december(self.scenario, 2027)["people"], 48e6)
        self.assertGreater(december(self.scenario, 2050)["people"], 64e6)

    def test_whole_payroll_and_protection(self):
        for m, w, p, s in zip(self.book["monthly"], *(self.book[k] for k in LEDGERS[:3]), strict=True):
            self.assertAlmostEqual(m["salary_m"] + m["private_earnings_m"], w["payroll_m"])
            self.assertEqual(m["paid_jobs"], w["paid_fte"])
            self.assertGreaterEqual(w["prior_paid_fte"] + 1e-6, w["released_fte"])
            self.assertAlmostEqual(
                w["opening_exposed_fte"] + w["released_fte"] - w["returning_fte"], w["exposed_fte"]
            )
            self.assertGreaterEqual(s["paid_m"] + s["offset_m"] + 1e-6, s["loss_m"])
            self.assertAlmostEqual(p["transition_m"], s["paid_m"])
            self.assertLessEqual(s["training_paid_m"], s["paid_m"] + 1e-6)
            self.assertAlmostEqual(s["outstanding_m"], 0)
            self.assertLessEqual(m["worker_cash_m"], m["worker_liquidity_m"] + 1e-6)
            self.assertLessEqual(m["gain_dividend_paid_m"], m["resident_distribution_m"] + 1e-6)
        self.assertEqual(self.book["transition_support"][0]["due_m"], 0)
        self.assertGreater(max(r["exposed_fte"] for r in self.book["worker_roles"]), 3e6)
        self.assertGreater(fsum(m["worker_bridge_m"] for m in self.book["monthly"]), 1e6)
        self.assertGreater(max(r["training_paid_m"] for r in self.book["transition_support"]), 0)

    def test_growth_and_delivery_are_counted_once(self):
        self.assertEqual(production_share([0, 20], [0.5, 0.5], 100, 100, 0)[2], 0)
        self.assertEqual(production_share([10, 20], [0.5, 0.5], 100, 80, 80)[2], 0)
        self.assertEqual(production_share([10, 20], [0.5, 0.5], 100, 80, 20), (20, 0.6, 12))
        self.assertEqual(self.book["resident_provision"][0]["growth_iqd"], 0)
        self.assertGreater(self.book["resident_provision"][-1]["growth_iqd"], 0)
        for p in self.book["resident_provision"]:
            self.assertAlmostEqual(
                p["settled_orders_m"],
                fsum(p[k + "_m"] for k in ("basic", "care", "shared", "elective", "catchup")),
            )
            self.assertAlmostEqual(
                p["opening_wallet_m"] + p["other_income_m"] - p["ordinary_spent_m"],
                p["closing_wallet_m"],
            )

    def test_changed_population_still_accounts_for_everyone(self):
        from iraq.life.catalogue import PATHS

        t = handover_terms()
        t["population"] = next(k for k in PATHS if k != t["population"])
        run = replay(**t)
        for i, y in enumerate(run["national"][1:]):
            self.assertAlmostEqual(
                run["programme_resident_provision"][12 * i]["people"], y["residents_m"] * 1e6, places=5
            )
        self.assertNotEqual(december(run, 2050)["people"], december(self.scenario, 2050)["people"])

    def test_unpaid_claim_carried_to_following_month(self):
        # Stress the national priority queue with a senior liability large
        # enough to exhaust cash in the first month of displacement.
        run = national_run(initial_worker_rights_m=55000)
        support = run["programme_transition_support"]
        i = next(i for i, r in enumerate(support) if r["due_m"] > 1)
        a, b = support[i : i + 2]
        self.assertGreater(a["rights_outstanding_m"], 0)
        self.assertEqual(b["rights_outstanding_m"], 0)
        self.assertGreater(a["due_m"], 0)
        self.assertEqual(a["paid_m"], 0)
        self.assertEqual(b["opening_claim_m"], a["due_m"])
        self.assertAlmostEqual(b["paid_m"], a["due_m"] + b["due_m"])

    def test_fx_held_separately_and_salary_not_an_export(self):
        foreign = self.book["personal_fx"]
        self.assertAlmostEqual(foreign[-1]["closing_usd_m"], 24 * 696.3)
        self.assertEqual(fsum(r["sold_usd_m"] for r in foreign), 0)
        for r in foreign:
            self.assertAlmostEqual(r["foreign_wage_usd_m"] + r["remittance_usd_m"], 696.3 / 12)
        for r in self.book["monthly"]:
            self.assertAlmostEqual(
                r["seller_net_fx_m"], r["export_payroll_exchange_m"] + r["seller_other_fx_m"]
            )
            self.assertAlmostEqual(r["export_payroll_iqd_m"], r["export_payroll_exchange_m"] * 1300)

    def test_elected_sale_from_savings_and_insufficient_balance(self):
        self.assertEqual(exchange(30, 0, 10, 0.5, 1300, 0)["closing_usd"], 40)
        with self.assertRaises(ValueError):
            exchange(12, 0, 0, 0, 1300, elected=13)
        run = national_run(fx_sales_m={"2027-02": 100}, initial_worker_rights_m=10)
        first, second = run["programme_personal_fx"][:2]
        self.assertEqual(first["sold_usd_m"], 0)
        self.assertAlmostEqual(second["closing_usd_m"], 696.3 / 6 - 100)
        self.assertAlmostEqual(second["converted_iqd_m"], 130000)
        rights = run["programme_transition_support"]
        self.assertEqual(rights[0]["rights_outstanding_m"], 10)
        self.assertEqual(rights[1]["rights_paid_m"], 10)
        for y in run["national"][1:]:
            self.assertAlmostEqual(
                y["closing_fx_bn"],
                y["opening_fx_bn"]
                + y["trade_bn"]
                + y["net_financing_bn"]
                + y["personal_conversion_bn"]
                - y["foreign_returns_bn"],
            )

    def test_local_failure_cannot_disappear_into_an_average(self):
        t = handover_terms()
        t["policy"]["handover"]["local"] = {
            "Nineveh": dict(price=1.25, access=1, wait_days=1, agreed_days=7, quality=True),
            "Anbar": dict(price=1, access=1, wait_days=30, agreed_days=7, quality=True),
        }
        t["policy"]["basket_stock"] = {"2050-06": {"Food and eating at home": 0}}
        run = replay(**t)
        regions = run["programme_regional_provision"]
        for r in regions:
            if r["area"] in ("Nineveh", "Anbar"):
                self.assertLess(r["coverage"], 1)
                self.assertFalse(r["financial_coverage"])
            if r["area"] == "Anbar":
                self.assertEqual(r["service_real_iqd"], 0)
        records = run["programme_resident_provision"]
        self.assertAlmostEqual(
            records[0]["short_people"],
            fsum(r["people"] for r in regions[:18] if r["area"] in ("Nineveh", "Anbar")),
        )
        self.assertAlmostEqual(records[-7]["short_people"], records[-7]["people"])
        self.assertGreater(records[-7]["missing_goods"], 0)
        self.assertEqual(records[-7]["growth_iqd"], 0)
        self.assertGreater(run["programme_transition_support"][-7]["due_m"], 0)

    def test_convergence_is_conditional(self):
        self.assertEqual(bridge(100, 101, 100, 0.25), 99.75)
        self.assertEqual(bridge(100, 300, 100, 0.5), 0)
        self.assertEqual(bridge(100, 299, 100, 0.5), 0.5)
        run = national_run(share_basis="minimum")
        self.assertGreater(december(run, 2050)["due_m"], 0)
        self.assertAlmostEqual(december(self.scenario, 2050)["due_m"], 0)

    def test_incomplete_population_payroll_and_double_counting_fail(self):
        for name, col in (
            ("transition_support", "paid_m"),
            ("personal_fx", "rate"),
            ("resident_provision", "people"),
            ("worker_roles", "payroll_m"),
            ("regional_provision", "people"),
            ("monthly", "gain_common_m"),
            ("statements", "family_iqd"),
        ):
            row = self.book[name][0]
            altered = self.book | {name: [row | {col: row[col] + 1}, *self.book[name][1:]]}
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit(altered, self.rule, 1300)
        for name in (*LEDGERS, "regional_provision", "necessities"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit(self.book | {name: self.book[name][1:]}, self.rule, 1300)

    def test_no_partial_population_input(self):
        for changes in (
            dict(taper=-1),
            dict(taper=1.1),
            dict(convert_share=True),
            dict(transfer_receipts_m=700),
            dict(fx_sales_m={"2051-01": 30}),
            dict(scope="part"),
            dict(panel=[]),
            dict(people=126000),
        ):
            with self.assertRaises(ValueError):
                validate(self.rule | changes)
