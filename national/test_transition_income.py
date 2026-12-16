"""Payment priority, scarce output, displaced purchases and foreign financing."""

from unittest import TestCase

from iraq.audit import verify_deliveries
from iraq.life import care_terms, replay, transition_terms
from iraq.life.issuance import Issuer
from iraq.life.publish import OPTIONS, TESTS, evaluate
from iraq.life.settlement import Policy


class TransitionIncome(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data = replay(**transition_terms())
        cls.months = cls.run_data["programme_monthly"]
        cls.reference = replay(**care_terms())

    def test_policy_is_explicit_and_replayable(self):
        t = transition_terms()
        self.assertEqual(t["changes"], TESTS["basketFirst"][1])
        self.assertEqual(t["policy"], OPTIONS["basketFirst"]["policy"])
        self.assertNotIn("basket_first", care_terms()["policy"])
        for changes in (dict(basket_first=False), dict(invoice_payroll=1),
                        dict(import_fallback=1.1), dict(import_fallback=-1),
                        dict(issue_mode="treasury"), dict(task_profile=None)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                Policy(**(t["policy"] | changes))

    def test_first_claim_and_no_earnings_throughout(self):
        self.assertEqual(len(self.months), 288)
        self.assertEqual(sum(m["guarantee_gap_m"] > 1e-7 for m in self.reference["programme_monthly"]), 48)
        for m in self.months:
            self.assertAlmostEqual(m["current_issue_m"], m["guarantee_due_m"])
            self.assertAlmostEqual(m["guarantee_arrears_m"], 0)
            self.assertAlmostEqual(m["treasury_credit_m"] + m["claim_issue_m"], 0)
            self.assertLessEqual(m["additional_local_m"], m["ready_local_m"] + 1e-7)
        for h in self.run_data["programme_statements"]:
            self.assertAlmostEqual(h["no_earnings_gap_iqd"], 0)
            self.assertAlmostEqual(h["current_issue_iqd"], h["required_iqd"])
            self.assertAlmostEqual(h["ordinary_spent_iqd"] + h["issued_iqd"], h["spent_iqd"])

    def test_tradeoff_and_external_account(self):
        years, prior = self.run_data["national"][1:], self.reference["national"][1:]
        self.assertGreater(sum(y["wallet_unfilled_bn"] for y in years[:4]), 0)
        self.assertGreater(sum(y["investment_bn"] for y in years[:4]),
                           sum(y["investment_bn"] for y in prior[:4]))
        for key in ("annual_real_gdp_bn", "annual_household_use_per_resident_usd", "hdi_care_target"):
            self.assertGreater(years[-1][key], prior[-1][key])
        self.assertLessEqual(sum(y["bridge_draw_bn"] for y in years), 150 + 1e-6)
        self.assertAlmostEqual(years[-1]["bridge_debt_bn"], 0)
        self.assertGreater(min(y["minimum_fx_bn"] for y in years), 0)
        for m in self.months:
            self.assertLessEqual(m["bridge_draw_m"], m["industrial_imports_m"] + 1e-6)
            self.assertAlmostEqual(m["fx_residual"], 0)
            self.assertAlmostEqual(m["cash_residual"], 0)

    def test_first_month_uses_only_already_deliverable_receipts(self):
        m = self.months[0]
        self.assertGreater(m["payroll_netted_m"], 0)
        self.assertLess(m["payroll_initial_ready"], m["basket_ready"])
        self.assertLess(m["payroll_certified_m"], m["current_issue_m"])
        self.assertLessEqual(m["payroll_netted_m"], m["payroll_certified_m"] * (1 - m["sales_tax_rate"]))
        self.assertAlmostEqual(m["private_earnings_m"], m["payroll_open_cash_m"] + m["payroll_netted_m"])
        # The basket has already been supplied. Only discretionary cash
        # spending remains, with no withdrawal of pre-existing savings.
        wallets = [h for h in self.run_data["programme_statements"] if h["year"] == 2027 and h["month"] == 1]
        self.assertTrue(wallets)
        for h in wallets:
            self.assertAlmostEqual(h["ordinary_spent_iqd"] + h["unfilled_iqd"] + h["food_rebate_iqd"],
                                   Policy().spend_surplus * h["other_income_iqd"])

    def test_no_qualified_goods_no_invoice_or_issue(self):
        t = transition_terms()
        t["policy"]["ready_share"] = 0
        months = replay(**t)["programme_monthly"]
        for m in months:
            self.assertEqual(m["basket_booked_m"] + m["issued_m"] + m["payroll_netted_m"], 0)
            self.assertGreater(m["guarantee_gap_m"], 0)
        self.assertGreater(months[0]["household_imports_m"], 0)

    def test_category_mismatch_and_price(self):
        issuer = Issuer()
        issuer.wants, issuer.supply = [0.9, 0.1], [0.1, 0.9]
        self.assertAlmostEqual(issuer.quote(100, 100, 1, 1), 20)
        self.assertAlmostEqual(issuer.quote(100, 100, 0.5, 2), 20)
        issuer.supply = [0, 1]
        self.assertAlmostEqual(issuer.quote(100, 1000, 1, 1), 10)

    def test_late_public_pay_cannot_repair_a_missed_month(self):
        t = transition_terms()
        t["policy"].update(remittance_lag=1, receipt_bridge=False)
        months = replay(**t)["programme_monthly"]
        self.assertGreater(months[0]["salary_arrears_m"], 0)
        self.assertGreater(months[0]["guarantee_gap_m"], 0)
        self.assertGreater(sum(m["claim_issue_m"] for m in months[1:]), 0)

    def test_automation_can_support_fewer_hours_after_commissioning(self):
        t = transition_terms()
        t["policy"].update(take_up_from=2034, take_up=0.2)
        years = replay(**t)["national"][1:]
        baseline = self.reference["national"][1:]
        self.assertEqual(sum(y["basket_short_months"] for y in years), 0)
        self.assertGreaterEqual(min(y["minimum_fx_bn"] for y in years),
                                min(y["minimum_fx_bn"] for y in baseline))
        self.assertLess(years[-1]["paid_h_per_adult"], baseline[-1]["paid_h_per_adult"])
        self.assertGreater(years[-1]["annual_household_use_per_resident_usd"],
                           baseline[-1]["annual_household_use_per_resident_usd"])

    def test_published_reservation_cannot_be_fabricated(self):
        years, report = evaluate(("fall1", "basketFirst"))
        rows = [r for r in years[1][3] if r["payer"] == "household"]
        supply = [r["supply_share"] for r in rows]
        policy = Policy(**transition_terms()["policy"])
        months = report["monthly"][:12]
        for field in ("basket_pool_m", "basket_ready", "basket_booked_m", "basket_reserved_m",
                      "payroll_certified_m", "payroll_initial_jobs", "payroll_netted_m",
                      "basket_fallback_m", "basket_first"):
            changed = months[0] | {field: months[0][field] + 10}
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_deliveries(rows, [changed, *months[1:]], supply, years[1][0],
                                  policy=policy, family=True, adapt=True)

    def test_one_opening_policy_and_separate_reference(self):
        from iraq.life import default_terms, shared_terms, DEFAULT_CASE
        from iraq.life.publish import FEATURED

        self.assertEqual(DEFAULT_CASE, "basketFirst")
        self.assertEqual(FEATURED, DEFAULT_CASE)
        self.assertEqual(default_terms(), transition_terms())
        self.assertEqual(OPTIONS["sharedProsperity"]["policy"], shared_terms()["policy"])
        self.assertEqual(OPTIONS["careInvestment"]["policy"], care_terms()["policy"])

    def test_utility_demand_is_independent_of_asset_life_and_market_assumptions(self):
        from engine.strategy import expansion_orders
        from iraq import DESIGN

        water = DESIGN["water"]
        items = {"solar": {"gwh_m": -1.42}, "water": {"units_m": 410000}, "desal": DESIGN["desal"]}
        gaps = {"solar": 20000, "desal": 1000}
        orders = expansion_orders(gaps, items, water, lambda key: 0)
        self.assertGreater(orders["solar"], 5800)
        self.assertGreater(orders["water"], 0)
        limited = expansion_orders(gaps, items, water, lambda key: orders["desal"])
        self.assertAlmostEqual(limited["desal"], 0)
        self.assertGreater(limited["water"], orders["water"])
        self.assertLess(limited["solar"], orders["solar"])
        lots = {v["id"]: v for v in self.run_data["programme_applications"] if v["year"] == 2028}
        for name, old_cap in (("solar", 25), ("desal", 15)):
            self.assertGreater(lots[name]["capital_m"], old_cap)
            self.assertLessEqual(lots[name]["capital_m"], lots[name]["request_m"])

    def test_preference_changes_reach_matching_suppliers_and_export_orders(self):
        from iraq.life.catalogue import DESIGN

        t = transition_terms()
        mix = list(DESIGN["shares"]["household_end"])
        mix[2], mix[8] = mix[8], mix[2]
        t["policy"]["order_mix"] = mix
        changed = replay(**t)

        def garments(run, key):
            return sum(r[key] for r in run["programme_domestic_bids"]
                       if r["line"] == "Locally designed garments")

        for key in ("requested_bn", "capital_bn", "filled_bn"):
            self.assertGreater(garments(changed, key), garments(self.run_data, key))
        for field in ("investment_bn", "sold_bn"):
            self.assertTrue(any(abs(a[field] - b[field]) > 1e-6
                                for a, b in zip(changed["trade"], self.run_data["trade"], strict=True)))

    def test_supplier_cash_is_reused_after_settlement(self):
        from iraq.life.accounts import USE_IMPORTS
        t = transition_terms()
        self.assertIsNone(t["policy"]["retained_payout"])
        self.assertGreater(sum(m["retained_release_m"] for m in self.months), 0)
        for m in self.months:
            self.assertAlmostEqual(m["producer_open_m"], m["firm_cash_m"] - m["firm_cash_change_m"])
            reserve = m["private_earnings_m"] + m["working_credit_m"]
            self.assertAlmostEqual(reserve, m["producer_reserve_m"])
            cover = m["imports_m"] + m["bridge_debt_m"] + m["bridge_interest_arrears_m"]
            self.assertAlmostEqual(cover, m["producer_fx_cover_m"])
            released = m["retained_release_m"]
            self.assertLessEqual(released * USE_IMPORTS, max(0, m["reserves_m"] - cover) + 1e-6)
            self.assertLessEqual(released, max(0, m["producer_open_m"] - reserve) + 1e-6)
            self.assertLessEqual(released, m["release_space_m"] + 1e-6)
            self.assertAlmostEqual(released, min(max(0, m["producer_available_m"] - reserve),
                                                 max(0, m["reserves_m"] - cover) / USE_IMPORTS,
                                                 m["release_target_m"]))
        t["policy"]["family_return"] = 0
        alt = replay(**t)
        # Retaining more cash cannot override a binding real or FX constraint.
        self.assertGreater(alt["programme_monthly"][-1]["firm_cash_m"], self.months[-1]["firm_cash_m"])
        for base, extra in zip(self.months, alt["programme_monthly"], strict=True):
            self.assertLessEqual(base["retained_release_m"],
                                 max(0, base["producer_available_m"] - base["producer_reserve_m"]) + 1e-6)
            self.assertAlmostEqual(base["retained_release_m"], extra["retained_release_m"])
            self.assertAlmostEqual(base["retail_price"], extra["retail_price"])

    def test_redemption_changes_deliveries_when_producer_cash_binds(self):
        t = transition_terms()
        t["policy"]["family_orders"] = 0.1
        base = replay(**t)
        t["policy"]["family_return"] = 0
        alt = replay(**t)
        self.assertTrue(any(
            m["retained_release_m"] > 0 and m["release_target_m"] > m["retained_release_m"]
            and abs(m["retained_release_m"] + m["producer_reserve_m"] - m["producer_available_m"]) < 1e-6
            for m in base["programme_monthly"]
        ))
        self.assertNotAlmostEqual(alt["national"][-1]["household_bn"], base["national"][-1]["household_bn"])
        self.assertNotAlmostEqual(alt["programme_monthly"][-1]["retail_price"],
                                  base["programme_monthly"][-1]["retail_price"])

    def test_resource_orders_are_reassessed_after_delivery(self):
        previous = 0
        responded = stopped = False
        for y in self.run_data["national"][1:]:
            bids = [r for r in self.run_data["programme_applications"] if r["year"] == y["year"]]
            self.assertEqual(len(bids), 13)
            for r in bids:
                self.assertAlmostEqual(previous, r["prior_blocked_m"])
                self.assertLessEqual(r["feedback_paid_m"], min(r["feedback_bid_m"], r["capital_m"]) + 1e-6)
                if r["feedback_bid_m"]:
                    self.assertGreater(previous, 0)
                    self.assertLessEqual(r["support_annual_m"], r["recoverable_m"])
                    self.assertLessEqual(r["recoverable_m"], previous)
                    responded |= r["feedback_paid_m"] > 0
            previous = bids[0]["blocked_core_m"]
            if responded and previous < 1e-6 and not any(b["feedback_bid_m"] for b in bids):
                stopped = True
        self.assertTrue(stopped)

    def test_isolated_support_comparison_preserves_normal_orders_and_diagnosis(self):
        t = transition_terms()
        with self.assertRaisesRegex(ValueError, "support order comparison"):
            Policy(**(t["policy"] | {"support_orders": "unknown"}))
        t["policy"]["support_orders"] = "neither"
        control = replay(**t)["programme_applications"]
        primary = self.run_data["programme_applications"]
        first = next(b["year"] for b in primary if b["feedback_bid_m"])
        self.assertEqual([b for b in control if b["year"] < first],
                         [b for b in primary if b["year"] < first])
        self.assertTrue(any(b["capital_m"] > 0 for b in control if b["id"] == "college"))
        self.assertFalse(any(b["feedback_bid_m"] or b["feedback_paid_m"] for b in control))
        self.assertTrue(any(b["response"] == "extra order omitted for comparison" for b in control))

    def test_insufficient_producer_cash_names_month_and_currency(self):
        from iraq.life.settlement import InputShortfall

        t = transition_terms()
        t["policy"]["ready_share"] = 0.25
        with self.assertRaisesRegex(InputShortfall, "2027-05 .*domestic producer cash"):
            replay(**t)

    def test_competitive_offer_can_retain_buyers_and_win_all_bids(self):
        from iraq.life.catalogue import settings, PRODUCTS
        from iraq.life.trade import market

        p = settings(changes=dict(service=200))
        book = next(s for s in PRODUCTS if s["name"] == "Books, publishing & information")
        strong = book | dict(loyalty=1, cost=0.1, terms=True)
        previous = market(p, strong, 24, 0, 1, 3, 1)
        current = market(p, strong, 24, 0, 1, 3, 1, feedback=True)
        self.assertAlmostEqual(previous["repeat_bn"], 0.95)
        self.assertAlmostEqual(previous["won_bn"], 0.85 * previous["bids_bn"])
        self.assertGreater(current["bids_bn"], 0)
        self.assertAlmostEqual(current["repeat_bn"], 1)
        self.assertAlmostEqual(current["won_bn"], current["bids_bn"])
        self.assertLessEqual(current["demand_bn"], strong["pool"])

    def test_contract_price_changes_repeat_sales_and_commissioning(self):
        from iraq.life.catalogue import PRODUCTS

        title = "Books, publishing & information"
        product = next(p for p in PRODUCTS if p["name"] == title)
        price = product["unit_price"]
        try:
            product["unit_price"] *= 2
            changed = replay(**transition_terms())
        finally:
            product["unit_price"] = price

        def receipts(run):
            return [r for r in run["trade"] if r["product"] == title and r["year"] > 2026]

        for row in receipts(self.run_data):
            self.assertAlmostEqual((row["new_units"] + row["repeat_units"]) * price / 1e9,
                                   row["sold_bn"])
        for field in ("investment_bn", "sold_bn", "repeat_bn"):
            self.assertLess(sum(r[field] for r in receipts(changed)),
                            sum(r[field] for r in receipts(self.run_data)))


class ResourceFeedback(TestCase):
    def setUp(self):
        self.items = {k: {"life_y": 10, "upkeep_share": 0.05} for k in ("college", "customs")}
        self.available = dict(technicians=100, seats=100, lab=45, port=75)
        self.needs = dict(technicians=100, seats=100, lab=90, port=100, core_m=100, blocked_m=50)

    def quote(self, previous=None, limits=None, pending=0, cost=1):
        from engine.feedback import support_orders

        return support_orders(self.needs if previous is None else previous,
                              self.available if limits is None else limits, pending, 0.75, self.items, cost)

    def test_only_expand_until_the_next_resource_binds(self):
        bid, reason = self.quote()
        self.assertEqual(reason["prior_constraint"], "lab")
        self.assertEqual(reason["target_fill"], 0.75)
        self.assertEqual(bid, {"college": 2.5, "customs": 0})
        # Test additional operational lab capacity. The next port order
        # is justified only once the lab can clear more of the queue.
        bid, reason = self.quote(limits=self.available | {"lab": 90})
        self.assertEqual(reason["prior_constraint"], "port")
        self.assertAlmostEqual(bid["customs"], 25 / 15)
        self.assertEqual(bid["college"], 0)
        self.assertEqual((bid, reason), self.quote(limits=self.available | {"lab": 90}))

    def test_existing_places_and_trainees_displace_new_orders(self):
        limits = self.available | dict(technicians=25, lab=90, port=100, seats=20)
        needs = self.needs | {"seats": 10}
        bids, _ = self.quote(needs, limits)
        self.assertAlmostEqual(bids["college"], (75 / 0.75 - 20) / 7)
        pending, _ = self.quote(needs, limits, pending=60)
        self.assertEqual(sum(pending.values()), 0)

    def test_decline_unsupported_expansion(self):
        for bid, reason in (self.quote({}), self.quote(self.needs | {"blocked_m": 0}),
                            self.quote(limits=self.needs), self.quote(cost=1000)):
            self.assertEqual(sum(bid.values()), 0, reason)
        self.assertEqual(self.quote(cost=1000)[1]["response"], "cost exceeds recoverable work")

    def test_price_changes_can_exceed_the_historical_band_and_fall_below_opening(self):
        from iraq.life.circulation import Circulation

        policy = Policy(**transition_terms()["policy"])
        for idle, filled, sign in ((0, 0, 1), (100, 100, -1)):
            r = dict(idle_m=idle, domestic_capacity_m=100, issue_stock_m=0)
            Circulation().close(r, policy, 100, filled)
            self.assertGreater(sign * (r["next_retail_price"] - 1), 0.04)

    def test_replay_ignores_legacy_market_and_import_maxima(self):
        from unittest.mock import patch
        from iraq import DESIGN

        with patch.dict(DESIGN, {"import_cap_m": 0}), patch.dict(DESIGN["desal"], {"market_m": 0}):
            changed = replay(**transition_terms())
        self.assertEqual(changed["programme_applications"], replay(**transition_terms())["programme_applications"])
