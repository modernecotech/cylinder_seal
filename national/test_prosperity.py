"""Regression cases from the independent 5ef99e3 distribution review."""

import json
from collections import Counter
from unittest import TestCase

from iraq.audit import verify_claims, verify_prosperity
from iraq.life import compare, default_terms, replay
from iraq.life.prosperity import commission, PURPOSES
from iraq.life.benefits import FoodLines
from iraq.life.catalogue import DATA
from iraq.life.claims import Claims
from iraq.life.settlement import Policy


class SharedProsperity(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = default_terms()
        cls.rule = cls.terms["policy"]["prosperity"]
        cls.results = compare()
        cls.months = cls.results["programme_monthly"]
        cls.years = cls.results["national"][1:]

    def test_readers_and_command_match(self):
        from iraq.life import DEFAULT_CASE
        from iraq.life.publish import TESTS, OPTIONS

        self.assertEqual(
            self.terms,
            dict(population="fall1", changes=TESTS[DEFAULT_CASE][1], **OPTIONS[DEFAULT_CASE]),
        )
        request = self.terms["policy"]["industry"]["orders_bn"]
        self.assertEqual(sum(request), 250)
        self.assertGreater(sum(y["industrial_order_bn"] for y in self.years[:2]), 100)
        self.assertGreater(self.years[0]["partnership_local_bn"], 0)
        self.assertEqual(self.years[0]["partnership_foreign_bn"], 0)
        self.assertGreater(self.years[-1]["partnership_foreign_bn"], 0)

    def test_same_payment_per_person_and_no_double_counting(self):
        self.assertEqual(self.months[0]["resident_distribution_m"], 0)
        self.assertGreater(sum(m["resident_distribution_m"] for m in self.months[:12]), 0)
        for prior, current in zip(self.months, self.months[1:]):
            self.assertAlmostEqual(
                current["resident_distribution_m"],
                self.rule["resident_share"] * (prior["free_operating_m"] - prior["owner_due_m"]),
            )
        for a in self.results["programme_annual"]:
            amounts = [
                h["dividend_m"] * 1e6 / h["people"]
                for h in self.results["programme_households"]
                if h["year"] == a["year"] and h["people"]
            ]
            self.assertEqual(len(amounts), 4)
            for amount in amounts:
                self.assertAlmostEqual(amount, a["distribution_usd"])

    def test_independent_audit_rejects_relabelled_or_unfunded_work(self):
        due = experience = 0
        for i, y in enumerate(self.years):
            months = self.months[12 * i : 12 * i + 12]
            if y["partnership_foreign_bn"] > 0:
                j = next(j for j, m in enumerate(months) if m["partnership_foreign_m"] > 0)
                for k in (
                    "environment_m",
                    "partnership_foreign_m",
                    "resident_distribution_m",
                    "partnership_floor_m",
                    "partnership_experience",
                ):
                    bad = months.copy()
                    bad[j] = months[j] | {k: months[j][k] + 1}
                    with self.assertRaises(ValueError):
                        verify_prosperity(y, bad, self.rule, due, experience)
                return
            due, experience = verify_prosperity(y, months, self.rule, due, experience)
        self.fail("No foreign work tested")

    def test_projects_fit_the_import_buffer_and_available_capacity(self):
        def quote(**changes):
            args = dict(
                cash=1000,
                fx=1000,
                bills=100,
                idle=1000,
                capacity=1000,
                permitted=True,
                flexible=0,
                kit=0.4,
                experience=60,
            )
            r = dict(bridge_debt_m=100)
            commission(self.rule, r, lambda *entry: None, **(args | changes))
            return r

        self.assertAlmostEqual(quote(fx=711)["partnership_foreign_m"], 11)
        self.assertAlmostEqual(quote(cash=10)["partnership_m"], 10)
        self.assertAlmostEqual(quote(idle=1)["partnership_local_m"], 1)
        self.assertAlmostEqual(quote(experience=0)["partnership_m"] * 60, quote()["partnership_m"])
        for terms in (dict(fx=700), dict(cash=0), dict(idle=0), dict(permitted=False)):
            self.assertEqual(quote(**terms)["partnership_m"], 0)
        local = quote(fx=0, idle=0, flexible=100)
        self.assertGreater(local["partnership_domestic_m"], 0)
        self.assertAlmostEqual(local["partnership_displaced_m"] * 0.6, local["partnership_local_m"])
        self.assertAlmostEqual(sum(local[k + "_m"] for k in PURPOSES), local["partnership_m"])

    def test_invalid_programmes(self):
        for bad in (
            dict(weights={}),
            dict(weights=dict.fromkeys(PURPOSES, 0.3)),
            dict(foreign_share=1),
            dict(cover_months=0),
            dict(ramp_months=0),
            dict(priority_share=-0.1),
            dict(resident_share=1.01),
            dict(capacity_share=True),
        ):
            with self.assertRaises(ValueError):
                Policy(prosperity=self.rule | bad)


class ResidentOutcomes(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.equity = replay()

    def test_care_only_repayments_follow_the_creditor(self):
        data = compare(
            policy={"issue_mode": "treasury", "monthly_iqd": 0, "supplement_iqd": 100000}
        )
        credits = 0
        for h in data["programme_statements"]:
            self.assertEqual(h["base_catchup_iqd"], 0)
            if h["group"] != "Care or disability example":
                self.assertEqual(h["care_catchup_iqd"], 0)
            credits += h["care_catchup_iqd"] * h["people"] / 1.3e9
        self.assertGreater(credits, 0)
        self.assertAlmostEqual(
            credits, sum(m["guarantee_catchup_m"] for m in data["programme_monthly"])
        )
        pay = next(e for e in data["programme_claims"] if e["kind"] == "care" and e["paid_m"])
        pay["group"] = "Other households"
        with self.assertRaisesRegex(ValueError, "Care claim"):
            verify_claims({k.removeprefix("programme_"): v for k, v in data.items()}, 1300)

    def test_old_wage_keeps_original_weights_and_due_month(self):
        bills = Claims()
        bills.settle((2027, 12), "salary", 100, 0, {("A", "salary"): 3, ("B", "salary"): 1})
        now = {("B", "salary"): 1, ("C", "salary"): 4}
        paid = bills.settle((2028, 1), "salary", 10, 80, now)
        self.assertEqual(paid, Counter({("A", "salary"): 60, ("B", "salary"): 20}))
        self.assertEqual(bills.balance["salary"], 30)
        self.assertEqual(bills.settle((2028, 2), "salary", 0, 20, now)["A", "salary"], 15)
        self.assertEqual(bills.events[-1]["due"], "2027-12")

    def test_payroll_not_positions_and_no_work_condition(self):
        stop = replay(changes={"halt": 1})
        refusal = compare(changes={"halt": 1}, policy={"take_up": 0})
        restart = compare(changes={"halt": 1}, policy={"restart_share": 0.001})
        self.assertGreater(sum(m["restart_m"] for m in restart["programme_monthly"]), 0)
        for m, quiet in zip(stop["programme_monthly"], refusal["programme_monthly"], strict=True):
            self.assertEqual(m["oil_m"], 0)
            self.assertEqual(quiet["private_earnings_m"], 0)
            self.assertEqual(quiet["guarantee_due_m"], m["guarantee_due_m"])
            self.assertLessEqual(m["paid_jobs"], m["accepted_jobs"])
            if not m["salary_m"] + m["private_earnings_m"]:
                self.assertEqual(m["employment"], 0)
        for y in stop["programme_annual"]:
            self.assertTrue(y["payroll_m"] or not y["employment"])
        self.assertGreater(
            stop["programme_annual"][-1]["offered_jobs"], stop["programme_annual"][-1]["employment"]
        )

    def test_shared_assets_pay_only_from_new_operating_surplus(self):
        retained = replay(ownership=0)
        leased = compare(policy={"tenure": "lease"})
        self.assertEqual(retained["national"][0], self.equity["national"][0])
        self.assertEqual(leased["national"][0], self.equity["national"][0])
        self.assertEqual(sum(m["owner_due_m"] for m in retained["programme_monthly"]), 0)
        self.assertGreater(
            self.equity["national"][-1]["household_bn"], retained["national"][-1]["household_bn"]
        )
        self.assertGreater(leased["national"][-1]["lease_bn"], 0)
        self.assertEqual(leased["national"][-1]["common_dividend_bn"], 0)
        self.assertGreater(self.equity["national"][-1]["common_dividend_bn"], 0)
        for v in self.equity["trade"]:
            if v["year"] > 2026:
                self.assertAlmostEqual(
                    v["margin_bn"], v["owner_accrual_bn"] + v["retained_margin_bn"]
                )
                if v["margin_bn"] <= 0 or not v["active_cost_bn"]:
                    self.assertEqual(v["owner_accrual_bn"], 0)
        loss = compare(policy={"default_year": 2037, "collection": 0.15})
        self.assertTrue(any(v.get("margin_bn", 0) < 0 for v in loss["trade"]))
        self.assertFalse(
            any(m["owner_due_m"] for m in loss["programme_monthly"] if m["year"] >= 2037)
        )

    def test_denial_and_local_fulfilment_are_distinct_from_currency_savings(self):
        p = json.loads((DATA.parent / "example.json").read_bytes())["plants"][0]
        trial = p | dict(imported=0, offers={"use": 1300}, foreign_share=0)
        r = compare(policy={"imports": "strict"}, plants=[trial])
        self.assertEqual(r["processors"][3]["status"], "commissioning")
        self.assertEqual(r["processors"][3]["opening_year"], 2031)
        self.assertGreater(r["processors"][5]["filled_local_bn"], 0)
        self.assertFalse(any(y["local_input_saving_bn"] for y in r["national"]))
        self.assertEqual(len({v["area"] for v in r["programme_input_orders"]}), 18)
        for v in r["programme_input_orders"]:
            self.assertEqual(v["imported_m"], 0)
            self.assertAlmostEqual(v["unmet_m"] + v["delivered_m"], v["requested_m"])
            if v["year"] < 2031:
                self.assertEqual(v["delivered_m"], 0)
        self.assertAlmostEqual(
            sum(v["delivered_m"] for v in r["programme_input_orders"]),
            sum(m["local_order_m"] for m in r["programme_monthly"]),
        )
        allowed = compare(
            policy={"imports": "strict", "approved_markets": ["Branded packaged food"]}
        )
        sold = {v["product"] for v in allowed["trade"] if v["sold_bn"] and v["year"] > 2026}
        self.assertEqual(sold, {"Branded packaged food"})

    def test_only_utilised_tools_reduce_the_cost_of_accepted_lots(self):
        tools = FoodLines()
        tools.open(1)
        self.assertEqual(tools.charge(0, 1, Policy())["food_rebate_m"], 0)
        self.assertEqual(tools.invest(2), 0)
        tools.open(2)
        tools.charge(500, 1, Policy())
        self.assertGreater(tools.invest(2), 0)
        tools.open(3)
        self.assertEqual(tools.charge(500, 0, Policy())["food_cost_gain_m"], 0)
        self.assertGreater(tools.charge(500, 1, Policy())["food_rebate_m"], 0)
        conventional = replay(changes={"robot": 0})
        self.assertEqual(conventional["national"][-1]["food_rebate_bn"], 0)
        self.assertLess(
            self.equity["programme_annual"][-1]["required_iqd"],
            conventional["programme_annual"][-1]["required_iqd"],
        )

    def test_voluntary_spending_and_inaccessible_service(self):
        frugal = compare(policy={"spend_surplus": 0, "staff": 0})
        self.assertTrue(
            all(not y["direct"] and not y["experiences_m"] for y in frugal["programme_annual"])
        )
        self.assertGreater(frugal["programme_annual"][-1]["voluntary_saving_m"], 0)
        y = self.equity["programme_annual"][-1]
        self.assertGreater(y["experiences_m"], 0)
        self.assertGreater(y["enterprise_saving_m"], 0)
        self.assertGreater(y["living_gap_m"], 0)
        with self.assertWarnsRegex(UserWarning, "recycle"):
            compare(changes={"recycle": 0})

    def test_new_buyer_survives_original_distributor_and_requires_source(self):
        args = json.loads((DATA.parent / "discovery.json").read_bytes())
        result = replay(**args)
        self.assertTrue(
            all(
                r["status"] == "closed" and r["exports_usd"] == 0
                for r in result["programme_ventures"]
                if r["team"] == "palm" and r["year"] > 2036
            )
        )
        product, study = result["trade"][-2:]
        self.assertGreater(product["repeat_bn"], 0)
        self.assertGreater(study["repeat_bn"], 0)
        disabled = replay(proposals=args["proposals"], ventures={"research": False})
        self.assertEqual(disabled["trade"][-1]["sold_bn"], 0)
        for r in result["trade"]:
            if not r["source_ready"]:
                self.assertEqual(r["sold_bn"] + r["investment_bn"], 0)

    def test_receipt_matches_funded_month_not_face_value(self):
        fixture = json.loads((DATA / "receipt.json").read_bytes())
        # This fixture spends an unrestricted Treasury credit. The production
        # credit is already paid to a supplier at the point of delivery.
        fiscal = compare(policy={"issue_mode": "treasury"})
        statement = next(
            h
            for h in fiscal["programme_statements"]
            if all(h[k] == fixture[k] for k in ("group", "year", "month"))
        )
        txn = next(
            t
            for t in fiscal["programme_transactions"]
            if all(t[k] == fixture[k] for k in ("item", "year", "month", "currency"))
        )
        self.assertEqual(txn["payer"], fixture["issuer"])
        self.assertEqual(round(statement["guaranteed_iqd"] * 1e6), fixture["credit_micro"])
        self.assertLess(fixture["credit_micro"], statement["entitlement_iqd"] * 1e6)
