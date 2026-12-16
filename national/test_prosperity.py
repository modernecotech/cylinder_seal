"""Regression cases from the independent 5ef99e3 distribution review."""

import json
from collections import Counter
from unittest import TestCase

from iraq.audit import verify_claims, verify_prosperity
from iraq.life import compare, shared_terms, replay
from iraq.life.prosperity import commission, PURPOSES
from iraq.life.benefits import FoodLines
from iraq.life.catalogue import DATA
from iraq.life.claims import Claims
from iraq.life.settlement import Policy


class SharedProsperity(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = shared_terms()
        cls.rule = cls.terms["policy"]["prosperity"]
        cls.results = replay(**shared_terms())
        cls.months = cls.results["programme_monthly"]
        cls.years = cls.results["national"][1:]

    def test_readers_and_command_match(self):
        from iraq.life import SHARED_CASE
        from iraq.life.publish import TESTS, OPTIONS

        self.assertEqual(
            self.terms,
            dict(population="fall1", changes=TESTS[SHARED_CASE][1], **OPTIONS[SHARED_CASE]),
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


class ResidentDemand(TestCase):
    @classmethod
    def setUpClass(cls):
        terms = json.loads((DATA.parent / "resident_demand.json").read_text())
        cls.policy = terms["policy"]
        cls.run_data = replay(**terms)
        cls.years = {y["year"]: y for y in cls.run_data["national"][1:]}
        cls.months = cls.run_data["programme_monthly"]

    def test_staging_uses_only_the_last_completed_year(self):
        from iraq.life.prosperity import resident_share

        rule = self.policy["prosperity"]
        first = next(year for year, y in self.years.items() if y["resident_share"] == 0.35)
        self.assertEqual(first, 2035)
        self.assertEqual(resident_share(rule, self.years[first - 2]), 0.14)
        prior = self.years[first - 1]
        self.assertEqual(resident_share(rule, prior), 0.35)
        for shortfall in (dict(source_machines_bn=0), dict(bridge_draw_bn=1), dict(essential_gap_bn=1)):
            self.assertEqual(resident_share(rule, prior | shortfall), 0.14)
        for before, after in zip(self.months, self.months[1:]):
            share = self.years[before["year"]]["resident_share"]
            payable = share * max(0, before["free_operating_m"] - before["owner_due_m"])
            self.assertAlmostEqual(after["resident_distribution_m"], payable)

    def test_repeat_visits_fit_cash_and_capacity(self):
        from iraq.life.catalogue import FORMATS

        offers = {f["name"]: f for f in FORMATS}
        leisure = {
            row["year"]: row["use_bn"] for row in self.run_data["uses"]
            if row["payer"] == "household" and row["category"] == "Culture, outings, sports and eating out"
        }
        for year, y in self.years.items():
            rows = [r for r in self.run_data["activities"] if r["year"] == year]
            self.assertEqual(len(rows), 14)
            self.assertLessEqual(sum(r["households_bn"] for r in rows), 0.30 * leisure[year] + 1e-8)
            budget = y["experiences_bn"] * self.policy["repeat_booking_share"]
            self.assertLessEqual(sum(r["repeat_requests_bn"] for r in rows), budget + 1e-8)
            for r in rows:
                f = offers[r["activity"]]
                first = r["resident_uses_m"] - r["repeat_uses_m"]
                self.assertLessEqual(r["repeat_uses_m"], first + 1e-8)
                self.assertLessEqual(r["repeat_bookings_bn"], r["repeat_requests_bn"] + 1e-8)
                if f["unit"] in ("game purchases", "account-years"):
                    self.assertEqual(r["repeat_uses_m"], 0)
                self.assertAlmostEqual(r["public_bn"], first * f["price"] * 0.25 / 1000)
                self.assertAlmostEqual(r["repeat_bookings_bn"], r["repeat_uses_m"] * f["price"] / 1000)
                self.assertAlmostEqual(r["households_bn"], 3 * r["public_bn"] + r["repeat_bookings_bn"])
                self.assertLessEqual(r["resident_uses_m"] + r["visitor_uses_m"], r["capacity_m"] + 1e-8)
                self.assertAlmostEqual(
                    r["requested_m"], r["resident_uses_m"] + r["unfunded_m"] + r["capacity_queue_m"]
                )
        self.assertGreater(sum(r["repeat_bookings_bn"] for r in rows), 2)
        self.assertTrue(any(r["repeat_requests_bn"] > r["repeat_bookings_bn"] for r in rows))

    def test_foreign_cash_waits_for_prior_investment_and_domestic_replacement(self):
        bought = [year for year, y in self.years.items() if y["outward_purchase_bn"]]
        self.assertEqual(bought, list(range(2041, 2049)))
        pause = self.years[bought[-1] + 1]
        self.assertLess(pause["producer_cash_bn"], pause["upkeep_bn"])
        for year, y in self.years.items():
            mature = sum(self.years[k]["outward_purchase_bn"] for k in bought if k <= year - 2)
            self.assertAlmostEqual(y["outward_income_bn"], 0.06 * mature)
            if year in bought:
                self.assertEqual(y["bridge_debt_bn"], 0)
                self.assertGreaterEqual(y["closing_fx_bn"], y["outward_floor_bn"])
                self.assertGreaterEqual(y["producer_cash_bn"], y["upkeep_bn"])
            self.assertAlmostEqual(
                y["annual_real_gdp_bn"], y["domestic_value_bn"] + y["net_export_fx_bn"]
            )
            self.assertAlmostEqual(y["household_bn"], y["local_household_bn"] + y["consumer_imports_bn"])
        self.assertGreater(self.years[2050]["outward_income_bn"], 1)

    def test_reject_early_income_inflated_stocks_and_unfunded_equity(self):
        from iraq.audit import verify_outward

        year = 2043
        y = self.years[year]
        prior = {k: v for k, v in self.years.items() if k < year}
        months = [m for m in self.months if m["year"] == year]
        rule = self.policy["outward"]
        verify_outward(y, months, rule, prior)
        for key in ("outward_stock_bn", "outward_income_bn", "outward_purchase_bn", "outward_floor_bn"):
            with self.assertRaises(ValueError):
                verify_outward(y | {key: y[key] + 1}, months, rule, prior)
        for bad in (dict(outward_income_m=1), dict(outward_purchase_m=1), dict(living_gap_m=1)):
            with self.assertRaises(ValueError):
                verify_outward(y, [months[0] | bad, *months[1:]], rule, prior)
        with self.assertRaises(ValueError):
            verify_outward(y, months, None, prior)

    def test_invalid_allocation_terms(self):
        policy = self.policy
        for bad in (
            dict(repeat_booking_share=1.1),
            dict(prosperity=policy["prosperity"] | dict(mature_share=-1)),
            dict(outward=policy["outward"] | dict(lag_years=0)),
            dict(outward=policy["outward"] | dict(net_yield=1.1)),
            dict(outward=policy["outward"] | dict(cover_months=0)),
            dict(sourcing=None),
        ):
            with self.assertRaises(ValueError):
                Policy(**(policy | bad))
