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
        t["policy"]["remittance_lag"] = 1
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
