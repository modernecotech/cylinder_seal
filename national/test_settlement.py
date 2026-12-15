"""Contracts for the national comparison, including failures of the proposed guarantee."""

from collections import Counter, defaultdict
import json
from unittest import TestCase

from iraq.audit import verify_deliveries, verify_settlement
from iraq.life import compare, replay
from iraq.life.catalogue import DATA, OPEN
from iraq.life.publish import OPTIONS


class Society(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = replay()
        cls.stop = replay(changes={"halt": 1})
        cls.steady = replay(changes={"oil": OPEN.oil})

    def test_receipts_follow_sales_and_expire(self):
        self.assertFalse(any(m["oil_m"] or m["crude_m"] for m in self.stop["programme_monthly"]))
        self.assertGreater(self.steady["programme_annual"][-1]["oil_receipts_m"], 0)
        self.assertNotEqual(
            self.stop["programme_applications"], self.steady["programme_applications"]
        )
        self.assertNotEqual(
            self.stop["programme_annual"][-1]["reserves"],
            self.steady["programme_annual"][-1]["reserves"],
        )
        previous = 0
        for m in self.base["programme_monthly"]:
            self.assertAlmostEqual(m["oil_m"], previous)
            previous = m["crude_m"] * 0.92 * 0.95
        self.assertTrue(all(m["oil_m"] == 0 for m in self.base["programme_monthly"][-11:]))
        immediate = compare(policy={"remittance_lag": 0})
        for m in immediate["programme_monthly"]:
            self.assertAlmostEqual(m["oil_m"], m["crude_m"] * 0.92 * 0.95)
            self.assertEqual(m["oil_due_m"], 0)

    def test_price_shock_reaches_capital_and_households(self):
        price = replay(future="oil-price")
        self.assertEqual(price["national"][:4], self.base["national"][:4])
        self.assertAlmostEqual(price["national"][4]["oil_bn"], OPEN.oil * 0.8)
        for key in ("investment_bn", "annual_real_gdp_bn", "closing_fx_bn"):
            self.assertNotEqual(price["national"][-1][key], self.base["national"][-1][key])
        self.assertNotEqual(price["programme_households"], self.base["programme_households"])

    def test_case_isolation_and_external_default(self):
        post = compare(**OPTIONS["post"])
        default = compare(**OPTIONS["default"])
        self.assertEqual(post["national"][:14], default["national"][:14])
        self.assertGreater(default["national"][14]["uncollected_bn"], 0)
        self.assertLess(
            default["national"][-1]["closing_fx_bn"], post["national"][-1]["closing_fx_bn"]
        )
        for r in default["trade"]:
            if r["year"] > 2026:
                self.assertAlmostEqual(r["delivered_bn"], r["sold_bn"] + r["uncollected_bn"])
                self.assertLessEqual(r["delivered_bn"], r["capacity_bn"] + 1e-8)
        self.assertFalse(any(m["oil_m"] for m in post["programme_monthly"] if m["year"] > 2040))

    def test_funded_claims_and_wallets(self):
        self.assertAlmostEqual(OPEN.pop * 1.2, 57.3788221173, places=6)
        self.assertGreater(max(m["guarantee_m"] for m in self.base["programme_monthly"]), 0)
        # These are the original conditions on the budget-only rule.
        previous = compare(**OPTIONS["treasury"])
        stopped = compare(changes={"halt": 1}, **OPTIONS["treasury"])
        for m in stopped["programme_monthly"]:
            self.assertAlmostEqual(m["guarantee_m"], 0)
            self.assertGreater(m["guarantee_arrears_m"], 0)
        balances = {}
        for h in self.base["programme_households"]:
            self.assertGreater(h["people"], 0)
            if h["group"] in balances:
                self.assertEqual(balances[h["group"]], h["opening_m"])
            balances[h["group"]] = h["balance_m"]
            self.assertAlmostEqual(
                h["received_m"],
                h["earnings_m"] + h["legacy_support_m"] + h["guarantee_m"] + h["dividend_m"],
            )
            self.assertAlmostEqual(
                h["opening_m"] + h["received_m"], h["balance_m"] + h["purchases_m"]
            )
            self.assertGreaterEqual(h["balance_m"], -1e-7)
        for m in self.base["programme_monthly"]:
            self.assertAlmostEqual(
                m["guarantee_due_m"] * 1300e6,
                self.base["programme_annual"][m["year"] - 2027]["population"] * 100000,
                delta=0.01,
            )
        for m in previous["programme_monthly"]:
            self.assertLessEqual(
                m["guarantee_m"],
                max(0, m["revenue_m"] - m["obligations_m"] + m["guarantee_m"]) + 1e-6,
            )

    def test_no_income_from_a_title_or_inaccessible_service(self):
        inaccessible = compare(policy={"staff": 0})
        self.assertGreater(inaccessible["programme_monthly"][0]["service_paid_m"], 0)
        for y in inaccessible["programme_annual"]:
            self.assertEqual(y["direct"], 0)
            self.assertIsNone(y["joint_access"])
        private = replay(ownership=0)
        self.assertTrue(any(y["beneficial_m"] for y in self.base["programme_annual"]))
        for y, other in zip(
            self.base["programme_annual"], private["programme_annual"], strict=True
        ):
            self.assertEqual(other["beneficial_m"], 0)
            self.assertEqual(y["guarantee_due_m"], other["guarantee_due_m"])
            self.assertLessEqual(y["cash"], y["guarantee_iqd"] / (y["required_iqd"] + 1e-9) + 1e-7)
        # Even the full illustrative transfer can leave a large choice and basket gap.
        end = self.steady["programme_annual"][-1]
        self.assertAlmostEqual(end["guarantee_iqd"], 100000)
        self.assertGreater(end["low_margin"], 0)
        self.assertGreater(end["living_gap_m"], 0)

    def test_restricted_imports_and_unfilled_activities(self):
        strict = compare(**OPTIONS["strict"])
        for m in strict["programme_monthly"]:
            self.assertAlmostEqual(m["imports_m"], m["capital_imports_m"] + m["oil_cost_m"])
            self.assertGreaterEqual(m["reserves_m"], 0)
        self.assertGreater(strict["programme_annual"][0]["blocked_m"], 0)
        self.assertGreater(strict["programme_equipment"][0]["unmet"], 0)
        self.assertEqual(strict["programme_equipment"][0]["saved_m"], 0)
        for r in self.base["activities"]:
            self.assertAlmostEqual(
                r["requested_m"], r["resident_uses_m"] + r["unfunded_m"] + r["capacity_queue_m"]
            )
        no_activity = replay(changes={"attend": 0})
        self.assertFalse(any(a["requested_m"] for a in no_activity["activities"]))
        self.assertEqual(
            [y["guarantee_due_m"] for y in self.base["programme_annual"]],
            [y["guarantee_due_m"] for y in no_activity["programme_annual"]],
        )

    def test_ledgers_with_local_input_replacement(self):
        result = replay(**json.loads((DATA.parent / "example.json").read_bytes()))
        self.assertTrue(any(y["foreign_returns_bn"] for y in result["national"]))
        ledger = defaultdict(Counter)
        ids = set()
        for t in result["programme_transactions"]:
            self.assertNotIn(t["transaction_id"], ids)
            ids.add(t["transaction_id"])
            self.assertAlmostEqual(t["iqd_m"], t["usd_m"] * 1300)
            actors = ledger[t["year"], t["month"]]
            actors[t["payer"]] -= t["usd_m"]
            actors[t["recipient"]] += t["usd_m"]
        for m in result["programme_monthly"]:
            actors = ledger[m["year"], m["month"]]
            self.assertAlmostEqual(actors["central"], 0)
            self.assertAlmostEqual(actors["households"], m["household_cash_change_m"])
            self.assertAlmostEqual(actors["firms"], m["firm_cash_change_m"])
            self.assertAlmostEqual(actors["external"], m["opening_fx_m"] - m["reserves_m"])
            self.assertAlmostEqual(actors["builders"], 0)

    def test_care_supplement_and_monthly_population_weights(self):
        case = compare(policy={"supplement_iqd": 25000})
        claims = case["programme_statements"][:4]
        people = case["programme_annual"][0]["population"]
        self.assertAlmostEqual(sum(h["people"] for h in claims), people)
        self.assertAlmostEqual(
            sum(h["entitlement_iqd"] * h["people"] for h in claims) / people, 101250
        )
        self.assertTrue(all(h["joint_access"] is None for h in claims))
        self.assertGreater(claims[-1]["required_iqd"], claims[0]["required_iqd"])
        self.assertAlmostEqual(
            sum(r["model_people"] for r in case["programme_regions"] if r["year"] == 2027), people
        )

    def test_profit_is_not_guaranteed_income(self):
        terms = dict(plan="export", future="durable", changes={"oil": OPEN.oil})
        public = compare(ownership=1, **terms)
        private = compare(ownership=0, **terms)
        self.assertGreater(sum(y["dividend"] for y in public["programme_annual"]), 0)
        for a, b in zip(public["programme_annual"], private["programme_annual"], strict=True):
            self.assertEqual(b["dividend"], 0)
            self.assertEqual(a["guarantee_due_m"], b["guarantee_due_m"])
            # Rebuild coverage from monthly bills at the prices actually paid.
            year = [r for r in public["programme_monthly"] if r["year"] == a["year"]]
            costs = sum(r["direct_service_m"] + r["required_m"] for r in year)
            self.assertAlmostEqual(a["cash"], sum(r["guarantee_m"] for r in year) / costs)

    def test_bad_policy_or_corrupted_result_fails(self):
        for policy in (
            {"monthly_iqd": -1},
            {"collection": 1.1},
            {"imports": "everything"},
            {"care_share": 1},
            {"oil_share": float("nan")},
            {"typo": 1},
        ):
            with self.assertRaises(ValueError):
                compare(policy=policy)
        for key in ("oil_m", "guarantee_m", "idle_m", "imports_m", "reserves_m"):
            months = [m.copy() for m in self.base["programme_monthly"][:12]]
            months[2][key] += 1
            with self.assertRaises(ValueError):
                verify_settlement(
                    self.base["national"][1], self.base["programme_annual"][0], months, 40000, 0, 0
                )


class ProductionMoney(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data = replay()
        cls.months = cls.run_data["programme_monthly"]

    def test_issue_is_the_default_even_in_a_deficit(self):
        m = self.months[0]
        self.assertLess(m["revenue_m"], m["obligations_m"])
        self.assertGreater(m["issued_m"], 0)
        self.assertEqual(m["treasury_credit_m"], 0)
        self.assertEqual(m["guarantee_m"], m["issued_m"])
        self.assertEqual(m["retired_m"], 0)
        self.assertGreater(max(m["retired_m"] for m in self.months), 0)
        for m in self.months:
            self.assertAlmostEqual(m["issued_m"] + m["physical_gap_m"], m["guarantee_due_m"])
        fixed = compare(**OPTIONS["fixed"])
        self.assertTrue(all(m["retail_price"] == 1 for m in fixed["programme_monthly"]))
        # Ordinary consumption now responds to income. Its capacity has to
        # be deducted before making any promise about year-end coverage.
        end = self.run_data["programme_annual"][-1]
        self.assertTrue(any(m["physical_gap_m"] > 0 for m in self.months))
        self.assertAlmostEqual(
            fixed["programme_annual"][-1]["guarantee_iqd"], 48247.770164, places=4
        )
        self.assertAlmostEqual(
            end["guarantee_due_m"],
            end["issued_m"] + end["physical_gap_m"],
        )

    def test_domestic_supply_and_orders_are_both_necessary(self):
        for policy in ({"ready_share": 0}, {"monthly_iqd": 0}, {"issue_mode": "treasury"}):
            case = compare(policy=policy)
            self.assertTrue(all(m["issued_m"] == 0 for m in case["programme_monthly"]))
            self.assertGreater(case["national"][-1]["exports_bn"], 0)
        case = compare(policy={"ready_share": 0})
        # Isolate the delivery by excluding it from the investment target.
        first = compare(**OPTIONS["prior"])["programme_monthly"][0]
        off = case["programme_monthly"][0]
        for field in ("reserves_m", "investment_m", "imports_m", "exports_m", "debt_m"):
            self.assertEqual(first[field], off[field])
        for field in ("private_use_m", "home_delivered_m", "goods_and_services_va_m"):
            self.assertAlmostEqual(first[field] - off[field], first["issued_m"])
        self.assertAlmostEqual(off["idle_m"] - first["idle_m"], first["issued_m"])

    def test_fulfilment_and_invoices(self):
        for result in (compare(**OPTIONS["living"]), self.run_data):
            for y in result["national"][1:]:
                items = [u for u in result["uses"] if u["year"] == y["year"]]
                self.assertAlmostEqual(
                    y["issued_bn"], sum(u["issued_for_delivery_bn"] for u in items)
                )
                for u in items:
                    self.assertAlmostEqual(
                        u["resident_order_bn"],
                        u["issued_for_delivery_bn"] + u["unavailable_bn"],
                    )
                    self.assertLessEqual(u["real_delivery_bn"], u["use_bn"] + 1e-9)
                    self.assertLessEqual(u["real_delivery_bn"], u["issued_for_delivery_bn"] + 1e-9)
                    if u["payer"] == "public":
                        self.assertEqual(u["issued_for_delivery_bn"], 0)

    def test_audit_rebuilds_every_category_from_available_volume(self):
        from iraq.life.catalogue import DESIGN

        supply = [share / 100 for share in DESIGN["shares"]["household_start"]]
        for i, year in enumerate(self.run_data["national"][1:]):
            items = [
                r.copy()
                for r in self.run_data["uses"]
                if r["year"] == year["year"] and r["payer"] == "household"
            ]
            months = [m.copy() for m in self.months[i * 12 : (i + 1) * 12]]
            verify_deliveries(items, months, supply, year)
            if not i:
                months[0]["issued_m"] -= 1
                with self.assertRaisesRegex(ValueError, "all matched orders settled"):
                    verify_deliveries(items, months, supply, year)
                months[0]["issued_m"] += 1
                items[0]["real_shortage_bn"] += 1
                with self.assertRaisesRegex(ValueError, "shortage at opening prices"):
                    verify_deliveries(items, months, supply, year)
            supply = [row["next_supply_share"] for row in items]

    def test_tastes_change_production_and_subsequent_investment(self):
        from iraq.life.catalogue import DESIGN

        shares = DESIGN["shares"]["household_end"].copy()
        shares[2] += 5
        shares[9] -= 5
        shifted = compare(policy={"order_mix": shares})

        # When all supply is taken, totals can stay the same even though the
        # composition of orders, deliveries and investment changes.
        def clothing(result):
            return [r for r in result["uses"] if r["category"] == DESIGN["householdTypes"][2]]

        original, changed = clothing(self.run_data), clothing(shifted)
        self.assertEqual(original[1]["supply_share"], changed[1]["supply_share"])
        self.assertGreater(changed[1]["targeted_tooling_bn"], original[1]["targeted_tooling_bn"])
        self.assertEqual(changed[2]["supply_share"], changed[1]["next_supply_share"])
        self.assertGreater(
            changed[-1]["issued_for_delivery_bn"], original[-1]["issued_for_delivery_bn"]
        )
        for y in shifted["national"][1:]:
            mix = [r for r in shifted["uses"] if r["year"] == y["year"]]
            self.assertAlmostEqual(sum(r["next_supply_share"] for r in mix), 1)
            self.assertLessEqual(
                sum(r["targeted_tooling_bn"] for r in mix),
                y["tooling_bn"] - y["plant_paid_bn"] + 1e-7,
            )
        # With more ready supply, some industries run out of orders. Verify
        # the resulting effects on aggregate issue and capital spending too.
        initial = compare(policy={"ready_share": 1, "monetary_rule": "fixed"})["national"]
        shifted = compare(policy={"ready_share": 1, "monetary_rule": "fixed", "order_mix": shares})[
            "national"
        ]
        self.assertNotAlmostEqual(initial[-1]["issued_bn"], shifted[-1]["issued_bn"])
        self.assertNotAlmostEqual(initial[-1]["investment_bn"], shifted[-1]["investment_bn"])

    def test_existing_savings_are_spent_before_new_issue(self):
        run = compare(**OPTIONS["drawdown"])
        months = run["programme_monthly"]
        start = (2040 - 2027) * 12
        self.assertEqual(months[:start], self.months[:start])
        self.assertGreater(months[start]["savings_spent_m"], 0)
        self.assertLess(months[start]["issued_m"], self.months[start]["issued_m"])
        self.assertLess(
            run["national"][-1]["resident_savings_bn"],
            self.run_data["national"][-1]["resident_savings_bn"],
        )
        for r in months:
            self.assertLessEqual(r["savings_spent_m"], r["savings_orders_m"] + 1e-8)
            self.assertLessEqual(r["savings_orders_m"], 0.02 * r["opening_wallet_m"] + 1e-8)
            self.assertAlmostEqual(
                r["issue_stock_m"], r["issue_open_m"] + r["issued_m"] - r["retired_m"]
            )

    def test_retries_fail_but_old_balances_cannot_block_new_deliveries(self):
        from iraq.life.issuance import Issuer
        from iraq.life.settlement import Policy

        issuer = Issuer()
        issuer.open_year(1, None)
        posted = []

        def pay(*entry):
            posted.append(entry)

        policy = Policy()
        first = dict(guarantee_due_m=100, retired_m=0, retail_price=1, ready_fraction=1)
        issuer.clear(1, policy, pay, first, 500, 100)
        self.assertAlmostEqual(issuer.stock, 100)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            issuer.clear(1, policy, pay, first, 500, 100)
        self.assertEqual(len(posted), 2)
        next_month = dict(guarantee_due_m=100, retired_m=10, retail_price=1, ready_fraction=1)
        issuer.clear(2, policy, pay, next_month, 500, 10)
        self.assertAlmostEqual(next_month["issued_m"], 100)
        self.assertAlmostEqual(issuer.stock, 190)
        # Supply worth 50 at opening prices buys the full 100 order at a quote of two.
        issuer.stock = 1e9
        issuer.supply = issuer.wants.copy()
        order = dict(guarantee_due_m=100, retired_m=0, retail_price=2, ready_fraction=1)
        issuer.clear(3, policy, pay, order, 50, 0)
        self.assertAlmostEqual(order["issued_m"], 100)
        self.assertAlmostEqual(order["additional_local_m"], 50)
        self.assertAlmostEqual(order["real_shortage_m"], 0)
        issuer.clear(4, policy, pay, order, 30, 0)
        self.assertAlmostEqual(order["issued_m"], 60)
        self.assertAlmostEqual(order["real_shortage_m"], 20)

    def test_issue_reaches_only_eligible_groups(self):
        case = compare(policy={"monthly_iqd": 0, "supplement_iqd": 100000})
        self.assertTrue(any(s["issued_iqd"] > 0 for s in case["programme_statements"]))
        for s in case["programme_statements"]:
            if s["group"] != "Care or disability example":
                self.assertEqual(s["issued_iqd"], 0)
            self.assertLessEqual(s["issued_iqd"], s["spent_iqd"] + 1e-6)

    def test_invalid_issue_rules_or_corrupted_stock(self):
        for rule in (
            {"issue_mode": "unknown"},
            {"invest_sales": 1},
            {"ready_share": 1.2},
            {"monetary_rule": "unknown"},
            {"monthly_iqd": None, "issue_mode": "treasury"},
            {"monthly_iqd": None, "supplement_iqd": 1},
            {"price_response": float("nan")},
            {"payroll_share": 2},
            {"return_share": -0.1},
            {"input_dependency": 1.1},
            {"savings_rate": 2},
            {"order_mix": [100]},
            {"order_mix": [8] * 10},
        ):
            with self.assertRaises(ValueError):
                compare(policy=rule)
        for field in (
            "issued_m",
            "issue_open_m",
            "issue_stock_m",
            "retired_m",
            "merchant_retired_m",
            "public_retired_m",
            "tracked_saved_m",
            "tracked_spent_m",
            "retail_price",
            "next_retail_price",
            "actual_purchases_m",
            "outside_stock_m",
            "ready_fraction",
            "ordinary_filled_m",
            "additional_local_m",
            "ordinary_local_m",
            "real_shortage_m",
            "sales_investment_m",
            "sales_machinery_m",
        ):
            months = [m.copy() for m in self.months[:12]]
            months[1][field] += 1
            with self.assertRaises(ValueError):
                verify_settlement(
                    self.run_data["national"][1],
                    self.run_data["programme_annual"][0],
                    months,
                    40000,
                    0,
                    0,
                )


class MonetaryCirculation(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data = replay()
        cls.months = cls.run_data["programme_monthly"]

    def test_saved_stock_and_respending_by_cohort(self):
        saved = Counter()
        for line in self.run_data["programme_statements"]:
            group = line["group"]
            scale = line["people"] / 1.3e9
            self.assertAlmostEqual(saved[group], line["tracked_open_iqd"] * scale)
            saved[group] += (line["tracked_wages_iqd"] - line["tracked_spent_iqd"]) * scale
            self.assertAlmostEqual(saved[group], line["tracked_saved_iqd"] * scale)
            self.assertLessEqual(line["tracked_saved_iqd"], line["closing_iqd"] + 1e-6)
            self.assertLessEqual(line["tracked_spent_iqd"], line["ordinary_spent_iqd"] + 1e-6)
        self.assertGreater(sum(saved.values()), 0)
        self.assertAlmostEqual(sum(saved.values()), self.months[-1]["tracked_saved_m"])
        for m in self.months:
            outside = m["issue_open_m"] - m["tracked_open_m"]
            self.assertLessEqual(m["public_retired_m"] + m["tracked_wages_m"], outside + 1e-7)
            self.assertAlmostEqual(
                m["outside_stock_m"],
                outside
                + m["issued_m"]
                - m["retired_m"]
                - m["tracked_wages_m"]
                + m["tracked_spent_m"],
            )

    def test_retirement_requires_returned_receipts(self):
        disabled = compare(**OPTIONS["noreturn"])
        self.assertTrue(any(m["tracked_spent_m"] > 0 for m in disabled["programme_monthly"]))
        self.assertTrue(all(m["merchant_retired_m"] == 0 for m in disabled["programme_monthly"]))
        self.assertGreater(sum(m["merchant_retired_m"] for m in self.months), 0)
        frozen = compare(policy={"payroll_share": 0})
        self.assertTrue(
            all(
                m["tracked_spent_m"] == m["merchant_retired_m"] == 0
                for m in frozen["programme_monthly"]
            )
        )
        self.assertTrue(any(m["public_retired_m"] > 0 for m in frozen["programme_monthly"]))

    def test_real_sales_and_price_path(self):
        fixed = compare(**OPTIONS["flatprices"])
        self.assertTrue(all(r["retail_price"] == 1 for r in fixed["programme_monthly"]))
        self.assertEqual(
            fixed["programme_monthly"][0]["private_use_m"], self.months[0]["private_use_m"]
        )
        self.assertTrue(any(m["next_retail_price"] > m["retail_price"] for m in self.months))
        self.assertTrue(any(m["next_retail_price"] < m["retail_price"] for m in self.months))
        for i, m in enumerate(self.months):
            if i:
                self.assertEqual(m["retail_price"], self.months[i - 1]["next_retail_price"])
            self.assertAlmostEqual(m["actual_purchases_m"] / m["retail_price"], m["private_use_m"])
            self.assertAlmostEqual(m["issued_m"] / m["retail_price"], m["additional_local_m"])
        last = self.run_data["programme_annual"][-1]
        self.assertLess(last["real_credit_iqd"], last["guarantee_iqd"])
        self.assertGreater(
            self.run_data["national"][-1]["nominal_purchases_bn"],
            self.run_data["national"][-1]["household_bn"],
        )

    def test_basket_orders_reflect_care_and_services_without_income_tests(self):
        path = compare(**OPTIONS["living"])
        for h in path["programme_statements"]:
            self.assertAlmostEqual(h["entitlement_iqd"], h["required_iqd"] + h["food_rebate_iqd"])
        for m in path["programme_monthly"]:
            self.assertAlmostEqual(
                m["guarantee_due_m"], m["required_m"] + m["food_rebate_m"] * m["retail_price"]
            )
        self.assertGreater(path["programme_annual"][-1]["guarantee_iqd"], 100000)
        self.assertGreater(path["programme_annual"][-1]["living_gap_m"], 0)

    def test_new_sales_enter_investment_after_deliveries_and_pay_for_imports(self):
        old = compare(**OPTIONS["prior"])["programme_monthly"]
        self.assertFalse(any(m["sales_investment_m"] for m in old))
        first, before = self.months[0], old[0]
        self.assertEqual(first["issued_m"], before["issued_m"])
        self.assertGreater(first["sales_investment_m"], 0)
        self.assertAlmostEqual(
            first["investment_m"] - before["investment_m"], first["sales_investment_m"]
        )
        self.assertAlmostEqual(
            before["reserves_m"] - first["reserves_m"], first["sales_machinery_m"]
        )
        self.assertAlmostEqual(
            before["idle_m"] - first["idle_m"],
            first["sales_investment_m"] - first["sales_machinery_m"],
        )
        for m in self.months:
            self.assertGreaterEqual(m["idle_m"], -1e-7)
            self.assertGreaterEqual(m["reserves_m"], -1e-7)
            self.assertLessEqual(m["sales_investment_m"], m["other_investment_m"] + 1e-7)
        off = compare(policy={"monthly_iqd": 0})
        self.assertFalse(any(m["sales_investment_m"] for m in off["programme_monthly"]))

    def test_living_cost_coverage_and_full_delivery_are_distinct(self):
        from compare_investment import investment_path

        rows = investment_path(("fall1", "living", 20))
        self.assertEqual([r["year"] for r in rows], list(range(2027, 2051)))
        self.assertEqual(
            [r["year"] for r in rows if r["all_monthly_costs_covered"]], [2048, 2049, 2050]
        )
        self.assertEqual([r["year"] for r in rows if r["all_orders_filled"]], [2049, 2050])
        self.assertGreater(rows[-1]["unfilled_claims_trillion_iqd"], 0)
        stress = investment_path(("fall1", "stress", 20))
        self.assertLess(stress[-1]["coverage_pct"], rows[-1]["coverage_pct"])
        self.assertGreater(stress[-1]["residents_with_shortfall"], 0)

    def test_complementary_capacity_and_inflation(self):
        from iraq.life.circulation import Circulation
        from iraq.life.settlement import Policy

        c = Circulation()
        rule = Policy(input_dependency=0.6)
        self.assertEqual(c.availability(rule, 0, 100, 1, 1, 0)["ready_fraction"], 0)
        self.assertEqual(c.availability(rule, 100, 100, 1, 0, 0)["ready_fraction"], 0.4)
        c.maintenance = 0.3
        self.assertEqual(c.availability(rule, 100, 100, 1, 0, 1)["ready_fraction"], 0.3)
        bad = {"idle_m": 0, "domestic_capacity_m": 10, "issue_stock_m": 0}
        c.close(bad, rule, 20, 10)
        price = c.price
        self.assertGreater(price, 1)
        c.close(dict(bad, idle_m=8), rule, 2, 2)
        self.assertLess(c.price, price)


class ProductiveInvestment(TestCase):
    @classmethod
    def setUpClass(cls):
        from iraq.life.publish import TESTS

        cls.changes = TESTS["competitive"][1]
        cls.policy = OPTIONS["competitive"]["policy"]
        cls.plan = compare(changes=cls.changes, policy=cls.policy)

    def test_coverage_and_capacity_against_both_allocations(self):
        years = self.plan["programme_annual"]
        final = self.plan["national"][-1]
        self.assertTrue(all(a["cash_failed_people"] == 0 for a in years[-9:]))
        self.assertTrue(all(a["physical_gap_m"] < 1e-6 for a in years[-3:]))
        self.assertGreater(years[-1]["guarantee_arrears_m"], 0)
        self.assertEqual(final["remaining_gap"], 0)
        for share in (20, 35):
            rows = compare(changes={"exportFund": share}, policy={"monthly_iqd": None})["national"]
            for field in (
                "exports_bn",
                "net_exports_bn",
                "repeat_sales_bn",
                "domestic_capacity_bn",
                "annual_household_use_per_resident_usd",
                "school_buildings_added_cumulative",
            ):
                self.assertGreater(final[field], rows[-1][field], (share, field))
            self.assertLess(
                sum(r["remaining_gap"] for r in self.plan["national"]),
                sum(r["remaining_gap"] for r in rows),
            )
            # The transition still delays schools despite catching up by 2050.
            self.assertLess(
                self.plan["national"][16]["school_buildings_added_cumulative"],
                rows[16]["school_buildings_added_cumulative"],
            )

    def test_unfilled_orders_redirect_only_subsequent_investment(self):
        from iraq.audit import verify_allocation
        from iraq.life.catalogue import settings

        inputs = settings(changes=self.changes)
        rows = self.plan["national"][1:]
        years = self.plan["programme_annual"]
        for y, a in zip(rows, years, strict=True):
            verify_allocation(y, a, inputs, self.policy)
        # A renewed shortage switches the shares back even after a full year.
        self.assertEqual([40, 20, 40], [r["export_share_pct"] for r in rows[16:19]])
        self.assertEqual([80, 60], [r["works_share_pct"] for r in rows[6:8]])
        with self.assertRaisesRegex(ValueError, "export share"):
            verify_allocation(rows[-1] | dict(export_share_pct=20), years[-1], inputs, self.policy)
        same = compare(changes=self.changes, policy=self.policy | dict(shortage_export_share=30))
        self.assertEqual(self.plan["programme_monthly"][:12], same["programme_monthly"][:12])
        self.assertNotEqual(rows[-1]["exports_bn"], same["national"][-1]["exports_bn"])

    def test_rank_only_unmet_buyer_demand_and_pay_for_capacity_once(self):
        from iraq.life.catalogue import PRODUCTS

        capital = {p["name"]: p["capital"] for p in PRODUCTS}
        sales = defaultdict(list)
        for line in self.plan["trade"]:
            sales[line["year"]].append(line)
        rationed = False
        commissioned = defaultdict(float)
        for year, lines in sales.items():
            unpaid = False
            for line in sorted(lines, key=lambda r: r["net_fx_per_capital"] or 0, reverse=True):
                name = line["product"]
                paid, asked = line["investment_bn"], line["requested_bn"]
                self.assertLessEqual(paid, asked + 1e-9)
                self.assertAlmostEqual(line["commissioned_bn"], commissioned[year, name])
                if paid > 1e-9:
                    self.assertGreater(line["net_fx_per_capital"], 0)
                    self.assertFalse(unpaid)
                    commissioned[year + 1, name] = paid / capital[name]
                if asked > paid + 1e-9:
                    unpaid = rationed = True
        self.assertTrue(rationed)

    def test_no_viable_export_orders_release_capital(self):
        for limits in (dict(collection=0), dict(imports="strict"), dict(take_up=0)):
            r = compare(changes=self.changes, policy=self.policy | limits)
            self.assertFalse(any(x["export_capital_bn"] for x in r["national"]))
            self.assertGreater(sum(x["home_bn"] for x in r["national"]), 0)

    def test_supply_and_savings_stress_expose_failures(self):
        stress = compare(changes=self.changes, **OPTIONS["competitiveBoth"])
        self.assertLess(stress["programme_annual"][-1]["covered"], 0.6)
        self.assertGreater(stress["programme_annual"][-1]["physical_gap_m"], 0)
        self.assertGreater(stress["programme_annual"][-1]["savings_spent_m"], 0)
        self.assertEqual(stress["national"][-1]["export_share_pct"], 20)

    def test_investment_input_contract(self):
        from iraq.life.settlement import Policy

        plan = self.policy["works_plan"]
        for change in (
            dict(shortage_export_share=101),
            dict(net_priority=1),
            dict(works_plan={}),
            dict(works_plan=plan | dict(from_year=2027.5)),
            dict(works_plan=plan | dict(shortage_share=True)),
            dict(works_plan=plan | dict(fulfilled_share=-1)),
            dict(works_plan=plan | dict(housing_priority=101)),
            dict(works_plan=plan, issue_mode="treasury"),
        ):
            with self.assertRaises(ValueError):
                Policy(**change)


class TaskEconomy(TestCase):
    @classmethod
    def setUpClass(cls):
        from iraq.life.publish import TESTS

        def run(key):
            return compare(changes=TESTS[key][1], **OPTIONS[key])

        cls.base = run("autonomy")
        cls.manual = run("noTasks")
        cls.short = run("allTasks")
        cls.unavailable = run("noVolunteers")

    def test_automation_comparison_terms_match_reader(self):
        from iraq.life.publish import TESTS

        terms = json.loads((DATA.parent / "productivity.json").read_text())
        self.assertEqual(
            terms, dict(population="fall1", changes=TESTS["autonomy"][1], **OPTIONS["autonomy"])
        )

    def test_orders_precede_output_and_service(self):
        rows = self.base["national"]
        self.assertGreater(rows[1]["task_capital_bn"], 0)
        self.assertEqual(rows[1]["task_saved_h"], 0)
        self.assertGreater(rows[2]["task_saved_h"], 0)
        self.assertGreater(rows[1]["grid_started_mw"], 18000)
        self.assertEqual(rows[1]["grid_online_mw"], 0)
        self.assertEqual(rows[2]["grid_online_mw"], 0)
        self.assertAlmostEqual(rows[3]["grid_online_mw"], rows[2]["grid_completed_mw"])
        self.assertGreater(rows[3]["task_grid_gwh"], 0)
        self.assertTrue(any(y["grid_requested_mw"] > y["grid_started_mw"] + 1 for y in rows[1:]))
        for y in rows[1:]:
            self.assertLessEqual(y["grid_started_mw"], y["grid_requested_mw"] + 1e-6)
            self.assertLessEqual(y["task_setup_h"], y["task_build_pool_h"] + 1e-6)
        self.assertTrue(any(m["task_surplus_gwh"] > 0 for m in self.base["programme_monthly"]))

    def test_time_savings_and_demand_change_real_output(self):
        fast, slow = self.base["national"], self.manual["national"]
        self.assertEqual(slow[-1]["task_saved_h"], 0)
        self.assertGreater(slow[-1]["grid_online_mw"], 0)
        benchmark = fast[0]["annual_real_gdp_bn"] * 1.10**24
        self.assertLess(slow[-1]["annual_real_gdp_bn"], benchmark)
        self.assertGreater(fast[-1]["annual_real_gdp_bn"], benchmark)
        for k in ("household_bn", "service_exports_bn", "annual_household_use_per_resident_usd"):
            self.assertGreater(fast[-1][k], slow[-1][k])
        self.assertLess(fast[-1]["required_work_h"], fast[-1]["task_work_h"] / 2)
        self.assertLess(
            self.short["programme_annual"][-1]["employment"],
            self.base["programme_annual"][-1]["employment"],
        )
        self.assertTrue(
            all(
                y["cash_failed_people"] == 0
                for y in self.short["programme_annual"]
                if y["year"] >= 2034
            )
        )

    def test_service_delivery_uses_consent_and_public_payments(self):
        lines = self.base["programme_services"]
        self.assertEqual(len(lines), 94 * 24)
        self.assertEqual(len(set(r["family"] for r in lines)), 12)
        self.assertTrue(all(0 <= r["delivered"] <= r["ordered"] + 1e-5 for r in lines))
        self.assertTrue(any(r["voluntary_h"] > 0 for r in lines))
        self.assertTrue(all(r["voluntary_h"] == 0 for r in self.unavailable["programme_services"]))
        self.assertLess(
            self.unavailable["national"][-1]["contract_cost_bn"],
            self.base["national"][-1]["contract_cost_bn"],
        )
        for m in self.base["programme_monthly"]:
            self.assertLessEqual(m["contract_cost_m"], m["service_paid_m"] + 1e-6)
            self.assertLessEqual(m["contract_fx_m"], m["service_imports_m"] + 1e-6)
            self.assertAlmostEqual(m["direct_service_m"], m["contract_cost_m"])

    def test_invented_hours_power_and_services_fail_the_audit(self):
        from iraq.audit import verify_productivity

        r = self.base
        tasks, services = r["programme_automation"][:12], r["programme_services"][:94]
        year, months = r["national"][1], r["programme_monthly"][:12]
        verify_productivity(year, months, tasks, services, None, None)
        for record, key in (
            (tasks[0], "saved_h"),
            (tasks[0], "installed_h"),
            (months[0], "task_gwh"),
            (services[0], "cost_m"),
            (year, "grid_online_mw"),
        ):
            original = record[key]
            try:
                record[key] += 1
                with self.assertRaises(ValueError):
                    verify_productivity(year, months, tasks, services, None, None)
            finally:
                record[key] = original

    def test_invalid_technology_assumptions_fail(self):
        from iraq.life.settlement import Policy

        for invalid in (
            dict(task_profile="perfect"),
            dict(technology_path="unknown"),
            dict(volunteer_hours=-1),
            dict(take_up_from=2025),
        ):
            with self.assertRaises(ValueError):
                Policy(**invalid)

    def test_unserved_power_is_ordered_even_if_legacy_electricity_is_cheaper(self):
        from engine.technology import energy
        from iraq.life.productivity import terms

        _, worlds, default = terms()
        world = worlds["defaults"] | dict(year=2027, kwh=0.001)
        policy = default | dict(energy="grid", power_m=1e8)
        funds = dict(cash_m=1e8, fx_m=1e8, hours=1e12, gwh=1e6, mm3=1e6)

        def order(state, load, year=2027, **limits):
            return energy.step(
                state, world | dict(year=year), policy, funds | limits, grid_demand_gwh=load
            )

        state = energy.opening()
        first = order(state, 150000)
        self.assertGreater(first["started_mw"], 0)
        self.assertEqual(first["supply_gwh"], 0)
        self.assertAlmostEqual(
            order(energy.opening(), 300000)["started_mw"], 2 * first["started_mw"]
        )
        self.assertAlmostEqual(order(state, 150000, 2028)["started_mw"], 0)
        self.assertGreater(order(state, 150000, 2029)["supply_gwh"], 0)
        self.assertEqual(order(energy.opening(), 0)["started_mw"], 0)
        for constraint in ("cash_m", "hours", "fx_m", "gwh", "mm3"):
            with self.subTest(constraint=constraint):
                self.assertEqual(
                    order(energy.opening(), 150000, **{constraint: 0})["started_mw"], 0
                )
        with self.assertRaises(ValueError):
            order(energy.opening(), -1)


class IndustrialFinancing(TestCase):
    @classmethod
    def setUpClass(cls):
        from iraq.life.publish import TESTS

        cls.terms = json.loads((DATA.parent / "hybrid.json").read_text())
        cls.hybrid = compare(**cls.terms)
        cls.cash = compare(changes=TESTS["cashBuild"][1], **OPTIONS["cashBuild"])

    def test_demand_and_credit_are_separate(self):
        from iraq.life.publish import TESTS

        self.assertEqual(
            self.terms, dict(population="fall1", changes=TESTS["hybrid"][1], **OPTIONS["hybrid"])
        )
        h, c = self.hybrid["national"][1:], self.cash["national"][1:]
        self.assertEqual(h[0]["annual_real_gdp_bn"], c[0]["annual_real_gdp_bn"])
        self.assertEqual(sum(y["bridge_draw_bn"] for y in c), 0)
        self.assertEqual(sum(y["industrial_requested_bn"] for y in h), 250)
        self.assertLess(
            sum(y["industrial_order_bn"] for y in c), sum(y["industrial_order_bn"] for y in h)
        )
        self.assertLess(sum(y["empty_fx_months"] for y in h), sum(y["empty_fx_months"] for y in c))
        self.assertTrue(all(y["bridge_unused_bn"] >= 0 for y in h))

    def test_physical_production_is_separate_from_financing(self):
        for y in self.hybrid["national"][1:]:
            self.assertAlmostEqual(
                y["annual_real_gdp_bn"], y["domestic_value_bn"] + y["net_export_fx_bn"]
            )
            self.assertAlmostEqual(
                y["household_bn"], y["local_household_bn"] + y["consumer_imports_bn"]
            )
            self.assertAlmostEqual(y["net_export_fx_bn"], 0.92 * y["oil_bn"] + y["net_exports_bn"])
        for m in self.hybrid["programme_monthly"]:
            self.assertLessEqual(m["bridge_draw_m"], m["industrial_imports_m"] + 1e-6)
            self.assertAlmostEqual(m["industrial_order_m"] * 0.85, m["industrial_imports_m"])
            self.assertAlmostEqual(
                m["opening_fx_m"]
                + m["net_export_fx_m"]
                + m["net_financing_m"]
                - m["consumer_imports_m"]
                - m["operating_imports_m"]
                - m["service_imports_m"]
                - m["capital_imports_m"]
                - m["foreign_returns_m"],
                m["reserves_m"],
            )
            if int(m["year"]) > 2031:
                self.assertEqual(m["bridge_draw_m"], 0)

    def test_service_and_commissioning_schedule(self):
        rows = self.hybrid["national"][1:]
        first = next(y["year"] for y in rows if y["bridge_draw_bn"] > 0)
        self.assertEqual(rows[0]["industrial_opened_bn"], 0)
        self.assertAlmostEqual(rows[2]["industrial_opened_bn"], rows[0]["industrial_order_bn"])
        self.assertEqual(next(y["year"] for y in rows if y["bridge_principal_bn"] > 0), first + 2)
        self.assertTrue(any(y["bridge_interest_bn"] > 0 and y["year"] < first + 2 for y in rows))
        self.assertAlmostEqual(
            sum(y["bridge_principal_bn"] for y in rows), sum(y["bridge_draw_bn"] for y in rows)
        )
        self.assertAlmostEqual(rows[-1]["bridge_debt_bn"], 0)
        self.assertAlmostEqual(rows[-1]["industrial_pipeline_bn"], 0)

    def test_loss_of_receipts_carries_arrears_and_never_creates_cash(self):
        terms = self.terms | dict(
            policy=self.terms["policy"] | dict(stop_year=2031, collection=0, default_year=2031)
        )
        rows = compare(**terms)["national"]
        self.assertGreater(rows[-1]["bridge_principal_arrears_bn"], 0)
        self.assertGreater(rows[-1]["bridge_interest_arrears_bn"], 0)
        self.assertAlmostEqual(rows[-1]["bridge_debt_bn"], rows[-1]["bridge_principal_arrears_bn"])
        self.assertLess(rows[-1]["net_reserves_bn"], 0)
        self.assertGreaterEqual(min(r["closing_fx_bn"] for r in rows), 0)

    def test_unused_and_exhausted_facilities(self):
        policy = self.terms["policy"]
        for limit, imports in [(5, "transition"), (100, "strict")]:
            terms = self.terms | dict(
                policy=policy
                | dict(industry=policy["industry"] | dict(line_bn=limit), imports=imports)
            )
            rows = compare(**terms)["national"][1:]
            self.assertAlmostEqual(
                sum(y["bridge_draw_bn"] for y in rows), 5 if imports == "transition" else 0
            )
            if imports == "strict":
                self.assertEqual(sum(y["industrial_order_bn"] for y in rows), 0)

    def test_unmatched_claims_fail_reconstruction(self):
        from iraq.audit import verify_external

        rows = self.hybrid["national"]
        prior = {r["year"]: r for r in rows[1:] if r["year"] < 2031}
        selected = next(r for r in rows if r["year"] == 2031)
        terms = self.terms["policy"]["industry"]
        months = [m.copy() for m in self.hybrid["programme_monthly"] if m["year"] == 2031]
        verify_external(selected, months, terms, prior)
        for field in (
            "bridge_draw_m",
            "bridge_principal_m",
            "bridge_interest_due_m",
            "local_public_m",
            "industrial_imports_m",
            "net_export_fx_m",
        ):
            with self.assertRaises(ValueError):
                verify_external(
                    selected, [months[0] | {field: months[0][field] + 1}] + months[1:], terms, prior
                )
        with self.assertRaises(ValueError):
            verify_external(selected | dict(industrial_opened_bn=0), months, terms, prior)

    def test_invalid_industrial_contracts_fail(self):
        from iraq.life.settlement import Policy

        for field, bad in (
            ("orders_bn", []),
            ("rate", -1),
            ("line_bn", -1),
            ("term", 0),
            ("cover_months", -1),
            ("build_years", 0),
            ("import_share", 1),
            ("unknown", 1),
        ):
            with self.assertRaises(ValueError):
                Policy(industry=self.terms["policy"]["industry"] | {field: bad})

    def test_separate_monthly_statements_reconcile_without_double_counting(self):
        h = self.hybrid
        for home, fx, m in zip(
            h["programme_domestic_account"],
            h["programme_foreign_account"],
            h["programme_monthly"],
            strict=True,
        ):
            self.assertEqual((home["year"], home["month"]), (fx["year"], fx["month"]))
            self.assertAlmostEqual(
                home["local_household_real_iqd_m"] + home["consumer_imports_real_iqd_m"],
                home["private_use_real_iqd_m"],
            )
            self.assertAlmostEqual(
                home["domestic_value_real_iqd_m"] / 1300 + fx["net_export_fx_m"],
                m["goods_and_services_va_m"],
            )
            self.assertAlmostEqual(
                fx["reserves_m"],
                fx["opening_fx_m"]
                + fx["net_export_fx_m"]
                + fx["net_financing_m"]
                - sum(
                    fx[k]
                    for k in (
                        "consumer_imports_m",
                        "service_imports_m",
                        "operating_imports_m",
                        "capital_imports_m",
                        "foreign_returns_m",
                    )
                ),
            )


class FreeCity(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = json.loads((DATA.parent / "free_city.json").read_text())
        cls.rule = cls.terms["policy"]["free_city"]
        cls.city = compare(**cls.terms)
        cls.months = cls.city["programme_monthly"]

    def alternative(self, **terms):
        policy = self.terms["policy"] | {"free_city": self.rule | terms}
        return compare(**(self.terms | {"policy": policy}))

    def test_only_funded_construction_and_actual_sales_reach_gdp(self):
        from iraq.audit import verify_domestic

        previous = None
        for y in self.city["national"]:
            verify_domestic(y | dict(experiment="free city"), previous)
            previous = y
        for m in self.months:
            self.assertAlmostEqual(
                m["city_equity_m"], m["city_builders_m"] + m["city_build_imports_m"]
            )
            self.assertAlmostEqual(m["city_value_m"], m["city_suppliers_m"] + m["city_returns_m"])
            self.assertAlmostEqual(m["city_net_fx_m"], m["city_suppliers_m"])
            self.assertAlmostEqual(m["issued_m"], m["additional_local_m"] * m["retail_price"])
            self.assertGreaterEqual(m["idle_m"], -1e-6)
            self.assertLessEqual(m["withdrawn_mm3"], 4500 + 1e-6)
            self.assertGreaterEqual(m["curtailed_gwh"], -1e-6)
            if m["year"] < 2035:
                self.assertFalse(m["city_exports_m"])
            if m["year"] >= 2040:
                self.assertFalse(m["city_equity_m"])
                self.assertGreater(m["city_exports_m"], 0)
        self.assertAlmostEqual(sum(m["city_equity_m"] for m in self.months), 4812)
        self.assertAlmostEqual(self.months[-1]["city_units"], 16000)
        self.assertAlmostEqual(self.months[-1]["city_sites"], 1200)

    def test_water_storage_must_be_funded_before_use(self):
        dry = self.alternative(storage_mm3=0, storage_cost_m=0)["programme_free_city"]
        self.assertGreater(next(m["year"] for m in dry if m["city_open"]), 2035)
        self.assertTrue(any(m["city_suspended"] for m in dry))
        self.assertTrue(any(m["city_mm3"] > m["city_withdrawal_mm3"] for m in self.months))
        self.assertLess(dry[-1]["city_units"], self.months[-1]["city_units"])

    def test_customers_must_cover_upkeep_and_imports(self):
        weak = self.alternative(visitor_usd=162.5, overseas_usd_per_firm=62500)
        self.assertFalse(
            any(m["city_exports_m"] or m["city_returns_m"] for m in weak["programme_free_city"])
        )
        self.assertTrue(weak["programme_free_city"][-1]["city_suspended"])

    def test_invalid_terms_and_invented_receipts_fail(self):
        from iraq.audit import verify_city
        from iraq.life.settlement import Policy

        for key, v in (
            ("storage_cost_m", 0),
            ("service_import_share", 0.65),
            ("airport_months", 0),
        ):
            with self.assertRaises(ValueError):
                Policy(task_profile="near", free_city=self.rule | {key: v})
        for key in (
            "city_exports_m",
            "city_stored_mm3",
            "city_payroll_m",
            "city_equity_m",
            "city_returns_m",
        ):
            rows = self.months[:-1] + [self.months[-1] | {key: self.months[-1][key] + 1}]
            with self.assertRaises(ValueError):
                verify_city(rows, self.rule)


class IraqiSuppliers(TestCase):
    @classmethod
    def setUpClass(cls):
        from iraq.life.publish import TESTS

        cls.terms = json.loads((DATA.parent / "sourcing.json").read_text())
        cls.local = compare(**cls.terms)
        cls.imported = compare(changes=TESTS["planBuild"][1], **OPTIONS["planBuild"])

    def test_default_selects_domestic_sourcing(self):
        from iraq.life import DEFAULT_CASE, default_terms
        from iraq.life.publish import TESTS

        self.assertEqual(DEFAULT_CASE, "sharedProsperity")
        self.assertEqual(default_terms()["policy"]["sourcing"], self.terms["policy"]["sourcing"])
        current = compare(changes=TESTS["makeBuild"][1], **OPTIONS["makeBuild"])
        for key in (
            "national",
            "programme_sourcing",
            "programme_foreign_account",
            "programme_monthly",
        ):
            self.assertEqual(current[key], self.local[key])
        self.assertLess(
            current["national"][-1]["imports_bn"], self.imported["national"][-1]["imports_bn"]
        )
        self.assertGreater(
            current["national"][-1]["local_investment_bn"],
            self.imported["national"][-1]["local_investment_bn"],
        )

    def test_population_overrides_retain_supplier_policy(self):
        current = compare(population="recent", ownership=0)
        from iraq.life import default_terms

        explicit = replay(**(default_terms() | {"population": "recent", "ownership": 0}))
        self.assertEqual(current["national"], explicit["national"])
        self.assertEqual(current["programme_sourcing"], explicit["programme_sourcing"])

    def test_matched_plans_and_first_delivery(self):
        from iraq.life.publish import TESTS

        self.assertEqual(
            self.terms,
            dict(population="fall1", changes=TESTS["makeBuild"][1], **OPTIONS["makeBuild"]),
        )
        self.assertEqual(
            OPTIONS["planBuild"]["policy"] | {"sourcing": self.terms["policy"]["sourcing"]},
            self.terms["policy"],
        )
        for a, b in zip(
            self.local["programme_monthly"], self.imported["programme_monthly"], strict=True
        ):
            if a["source_delivered_m"] > 1e-6:
                self.assertAlmostEqual(a["issued_m"], b["issued_m"])
                self.assertAlmostEqual(a["imports_m"] + a["source_saved_m"], b["imports_m"])
                self.assertAlmostEqual(a["reserves_m"] - a["source_saved_m"], b["reserves_m"])
                self.assertAlmostEqual(
                    a["goods_and_services_va_m"] - a["source_saved_m"], b["goods_and_services_va_m"]
                )
                break
            self.assertAlmostEqual(a["reserves_m"], b["reserves_m"])
        else:
            self.fail("No domestic deliveries")

    def test_equipment_and_foreign_content(self):
        local = self.local["national"][1:]
        self.assertFalse(any(y["source_delivered_bn"] for y in local if not y["supplier_bn"]))
        self.assertTrue(
            any(
                y["source_machines_bn"] > 0.5 * y["source_machines_orders_bn"]
                for y in local
                if y["year"] <= 2035
            )
        )
        self.assertLess(local[-1]["imports_bn"], self.imported["national"][-1]["imports_bn"])
        for y in local:
            delivered = y["source_delivered_bn"]
            self.assertAlmostEqual(y["source_raw_bn"], 0.12 * delivered)
            self.assertAlmostEqual(y["source_advanced_bn"], 0.05 * delivered)
            self.assertLessEqual(y["source_saved_bn"], y["source_spare_bn"] + 1e-6)
            self.assertLessEqual(y["task_grid_imports_bn"], y["task_grid_equipment_bn"] + 1e-6)
            self.assertAlmostEqual(
                y["inputs_bn"],
                sum(v["inputs_bn"] for v in self.local["trade"] if v["year"] == y["year"])
                + 0.28 * y["legacy_bn"],
            )
            self.assertAlmostEqual(
                y["source_factory_bn"] + y["source_business_bn"],
                sum(v["iraqi_inputs_bn"] for v in self.local["trade"] if v["year"] == y["year"]),
            )

    def test_short_fx_can_still_buy_local_machines(self):
        terms = self.terms | {"changes": self.terms["changes"] | {"halt": 1}}
        rows = compare(**terms)["programme_monthly"]
        added = [m for m in rows if m["source_extra_capital_m"] > 1e-6]
        self.assertTrue(added)
        for m in added:
            self.assertGreaterEqual(m["reserves_m"], 0)
            self.assertGreaterEqual(
                m["source_machines_m"] + 1e-6, m["source_extra_capital_m"] * m["machinery_share"]
            )

    def test_reject_double_use_and_unpaid_inputs(self):
        from iraq.audit import verify_sourcing
        from iraq.life.settlement import Policy

        rules = self.terms["policy"]["sourcing"]
        for change in (dict(raw_share=0.95), dict(advanced_share=-0.1), dict(experience_bn=0)):
            with self.assertRaises(ValueError):
                Policy(sourcing=rules | change)
        year = self.local["national"][1]
        months = self.local["programme_monthly"][:12]
        for field in (
            "source_raw_m",
            "source_spare_m",
            "source_machines_m",
            "source_prior_sales_m",
            "source_qualified_m",
        ):
            altered = [months[0] | {field: months[0][field] + 1}] + months[1:]
            with self.assertRaises(ValueError):
                verify_sourcing(year, altered, rules, 0, 0)
