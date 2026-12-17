"""The worker panel must close against the national accounts, including under stress."""

import unittest
from copy import deepcopy
from unittest.mock import patch
from math import fsum

from iraq.life import handover_terms, replay
from iraq.life.handover import LEDGERS, audit, bridge, exchange, production_share, validate


def run_panel(**changes):
    terms = handover_terms()
    terms["policy"]["handover"].update(changes)
    return replay(**terms)


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenario = run_panel()
        cls.rule = handover_terms()["policy"]["handover"]
        cls.book = {
            k.removeprefix("programme_"): v
            for k, v in cls.scenario.items()
            if k.startswith("programme_")
        }

    def person(self, name, ledger):
        return [r for r in self.book[ledger] if r["person"] == name]

    def test_equal_from_first_month(self):
        for k in LEDGERS:
            self.assertEqual(len(self.book[k]), 2880)
        for worker, student, carer in zip(
            *(self.person(n, "resident_provision") for n in ("packer", "student", "carer")), strict=True
        ):
            self.assertGreater(student["common_iqd"], 0)
            self.assertAlmostEqual(worker["common_iqd"], student["common_iqd"])
            self.assertAlmostEqual(carer["common_iqd"], student["common_iqd"])
            self.assertGreater(carer["care_iqd"], 0)
            self.assertEqual(student["care_iqd"], 0)
            self.assertEqual(student["transition_iqd"], 0)
            self.assertEqual(student["domestic_earned_iqd"], 0)
            self.assertEqual(student["physical_access"], "unverified")
        self.assertTrue(
            any(r["gain_dividend_iqd"] > 0 for r in self.person("student", "resident_provision"))
        )

    def test_notice_then_automation_without_loss_of_income(self):
        work = self.person("packer", "worker_roles")
        self.assertEqual(work[0]["status"], "notice")
        self.assertEqual(work[-1]["paid_h"], 0)
        self.assertGreater(work[-1]["first_change"], work[0]["notice_month"])
        for w, p in zip(work, self.person("packer", "resident_provision"), strict=True):
            self.assertAlmostEqual(w["opening_real_iqd"], w["contracted_real_iqd"] + w["loss_real_iqd"])
            protection = (
                p["transition_iqd"]
                + max(0, p["delivered_real_iqd"] - p["reference_real_iqd"]) * p["local_price"]
            )
            self.assertGreaterEqual(protection + 1e-5, w["loss_real_iqd"] * p["national_price"])
        self.assertEqual(self.person("packer", "transition_support")[-1]["due_iqd"], 0)

    def test_paid_learning_transfer_and_voluntary_hours(self):
        training = self.person("fabricator", "worker_roles")
        self.assertEqual(sum(r["training_h"] > 0 for r in training), 6)
        self.assertTrue(all(r["learning_real_iqd"] > 0 for r in training if r["training_h"]))
        self.assertEqual(training[-1]["new_role"], "Robot maintenance")
        self.assertEqual(training[-1]["paid_h"], training[-1]["opening_hours"])
        self.assertEqual(self.person("fabricator", "transition_support")[-1]["due_iqd"], 0)
        self.assertGreater(self.person("technician", "worker_roles")[-1]["transfer_h"], 0)
        self.assertLess(self.person("studio", "worker_roles")[-1]["chosen_h"], 125)
        for n in ("studio", "student", "remote", "retired", "carer"):
            self.assertFalse(any(r["due_iqd"] for r in self.person(n, "transition_support")))

    def test_preserves_rights_separately(self):
        rights = self.person("packer", "transition_support")
        self.assertEqual(rights[0]["wage_right_paid_iqd"], 0)
        self.assertEqual(rights[1]["opening_wages_iqd"], 145000)
        self.assertEqual(fsum(r["wage_right_paid_iqd"] for r in rights), 145000)
        self.assertEqual(fsum(r["contract_paid_iqd"] for r in rights), 90000)
        self.assertTrue(
            all(r["pension_iqd"] == 365000 for r in self.person("retired", "resident_provision"))
        )

    def test_taper_has_no_deadline_or_cliff(self):
        self.assertEqual(bridge(100, 100, 100, 1), 100)
        self.assertEqual(bridge(100, 101, 100, 0.25), 99.75)
        self.assertEqual(bridge(100, 300, 100, 0.5), 0)
        self.assertEqual(bridge(100, 299, 100, 0.5), 0.5)
        self.assertEqual(bridge(0, 90, 100, 1), 0)

    def test_additional_share_requires_a_complete_mix_and_net_time(self):
        self.assertEqual(production_share([0, 20], [0.5, 0.5], 100, 100, 0)[2], 0)
        self.assertEqual(production_share([10, 20], [0.5, 0.5], 100, 80, 80)[2], 0)
        self.assertEqual(production_share([10, 20], [0.5, 0.5], 100, 80, 20), (20, 0.6, 12))
        self.assertEqual(self.person("student", "resident_provision")[0]["growth_iqd"], 0)
        self.assertGreater(self.person("student", "resident_provision")[-1]["growth_iqd"], 0)

    def test_minimum_alone_does_not_end_support(self):
        run = run_panel(share_basis="minimum")
        records = [s for s in run["programme_transition_support"] if s["person"] == "packer"]
        self.assertTrue(any(r["paid_iqd"] for r in records))
        self.assertGreater(records[-1]["due_iqd"], 0)
        self.assertEqual(self.person("packer", "transition_support")[-1]["due_iqd"], 0)

    def test_elected_sale_from_savings_and_failed_sale(self):
        self.assertEqual(exchange(30, 0, 10, 0.5, 1300, 0)["closing_usd"], 40)
        self.assertEqual(exchange(10, 5, 0, 0, 1300, 0.5, elected=12)["converted_iqd"], 7800)
        with self.assertRaises(ValueError):
            exchange(12, 0, 0, 0, 1300, elected=13)
        run = run_panel(fx_sales={"2027-02": {"remote": 1600}, "2027-03": {"remote": 0}})
        first, second, third = [s for s in run["programme_personal_fx"] if s["person"] == "remote"][:3]
        self.assertEqual(first["sold_usd"], 0)
        self.assertEqual(second["closing_usd"], 800)
        self.assertEqual(second["converted_iqd"], 1600 * 1300)
        self.assertEqual(third["sold_usd"], 0)
        self.assertEqual(third["closing_usd"], 2000)

    def test_national_fx_and_gains(self):
        for y in self.scenario["national"][1:]:
            self.assertAlmostEqual(
                y["closing_fx_bn"],
                y["opening_fx_bn"]
                + y["trade_bn"]
                + y["net_financing_bn"]
                + y["personal_conversion_bn"]
                - y["foreign_returns_bn"],
            )
        for m in self.book["monthly"]:
            self.assertLessEqual(m["worker_cash_m"], m["worker_liquidity_m"] + 1e-6)
            self.assertLessEqual(m["gain_dividend_paid_m"], m["resident_distribution_m"] + 1e-6)
            self.assertLessEqual(m["gain_workers_m"], m["worker_bridge_m"] + 1e-6)
            self.assertAlmostEqual(
                m["seller_net_fx_m"], m["export_payroll_exchange_m"] + m["seller_other_fx_m"]
            )

    def test_failed_local_and_physical_delivery(self):
        t = handover_terms()
        t["policy"]["handover"]["local"] = {
            "Nineveh": dict(price=1.25, access=1, wait_days=1, agreed_days=7, quality=True),
            "Anbar": dict(price=1, access=1, wait_days=30, agreed_days=7, quality=True),
        }
        t["policy"]["basket_stock"] = {"2035-06": {"Food and eating at home": 0}}
        residents = replay(**t)["programme_resident_provision"]
        for r in residents:
            if r["region"] in ("Nineveh", "Anbar"):
                self.assertLess(r["covered_share"], 1)
                self.assertFalse(r["financial_coverage"])
            if r["region"] == "Anbar":
                self.assertEqual(r["service_real_iqd"], 0)
            if (r["year"], r["month"]) == (2035, 6):
                self.assertGreater(r["missing_goods"], 0)
                self.assertEqual(r["physical_access"], "short")

    def test_short_of_employer_cash_preserves_the_claim(self):
        from iraq.life.handover import Handover

        settle = Handover.settle

        def one_month_without_cash(panel, book, month, post, row, earned, dividend, capacity):
            if (book.case["year"], month) == (2028, 1):
                capacity = 0
            return settle(panel, book, month, post, row, earned, dividend, capacity)

        with patch.object(Handover, "settle", one_month_without_cash):
            run = run_panel()
        first, second = [
            r
            for r in run["programme_transition_support"]
            if r["person"] == "packer" and r["year"] == 2028
        ][:2]
        self.assertGreater(first["due_iqd"], 0)
        self.assertEqual(first["paid_iqd"], 0)
        self.assertEqual(second["opening_claim_iqd"], first["due_iqd"])
        self.assertAlmostEqual(second["paid_iqd"], first["due_iqd"] + second["due_iqd"])

    def test_loss_of_delivery_reopens_a_paid_off_bridge(self):
        t = handover_terms()
        t["policy"]["basket_stock"] = {"2048-06": {"Food and eating at home": 0}}
        run = replay(**t)
        packer = [
            p
            for p in run["programme_resident_provision"]
            if p["person"] == "packer" and p["year"] == 2048
        ]
        self.assertAlmostEqual(packer[4]["transition_iqd"], 0)
        self.assertEqual(packer[5]["growth_iqd"], 0)
        self.assertGreater(packer[5]["transition_iqd"], 0)
        self.assertFalse(packer[5]["financial_coverage"])

    def test_audit_rejects_forgery_and_missing_records(self):
        for name, col in (
            ("transition_support", "paid_iqd"),
            ("personal_fx", "rate"),
            ("resident_provision", "common_iqd"),
            ("worker_roles", "chosen_h"),
            ("monthly", "gain_common_m"),
            ("statements", "family_iqd"),
        ):
            row = self.book[name][0]
            altered = self.book | {name: [row | {col: row[col] + 1}, *self.book[name][1:]]}
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit(altered, self.rule, 1300)
        with self.assertRaisesRegex(ValueError, "missing protected goods"):
            audit(self.book | {"necessities": self.book["necessities"][1:]}, self.rule, 1300)

    def test_reject_duplicate_people_and_invalid_elections(self):
        for changes in (
            dict(taper=-1),
            dict(taper=1.1),
            dict(transfer_pay=float("nan")),
            dict(learning_pay=True),
            dict(fx_sales={"2051-01": {"driver": 30}}),
            dict(fx_sales={"2028-10": {"missing": 50}}),
        ):
            with self.assertRaises(ValueError):
                validate(self.rule | changes)
        rule = deepcopy(self.rule)
        rule["panel"].append(rule["panel"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(rule)
