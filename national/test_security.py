"""Survival is a per-month constraint. Credit is an input to a replay, never household income."""

from copy import deepcopy
from unittest import TestCase

from iraq.audit import verify_receipts
from iraq.life import replay, transition_terms
from iraq.life.security import assess, plan, standby
from iraq.life.settlement import Policy


class HouseholdSecurity(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = transition_terms()
        cls.result = replay(**cls.terms)

    def test_single_group_miss_fails_and_later_payment_cannot_cure_it(self):
        self.assertTrue(assess(self.result)["timing_test_passed"])
        rows = list(self.result["programme_statements"])
        rows[0] = rows[0] | dict(current_issue_iqd=0)
        rows[-1] = rows[-1] | dict(claim_issue_iqd=rows[0]["required_iqd"])
        result = self.result | dict(programme_statements=rows)
        score = assess(result)
        self.assertFalse(score["covered"])
        self.assertEqual(score["short_group_months"], 1)
        self.assertEqual(score["first_short"], "2027-01")
        self.assertEqual(score["first_groups"], rows[0]["group"])
        rows.pop()
        with self.assertRaisesRegex(ValueError, "unrepresented residents"):
            assess(result)

    def test_payments_do_not_prove_joint_access(self):
        check = assess(self.result)
        self.assertTrue(check["covered"])
        self.assertGreater(check["years_with_housing_gap"], 0)
        self.assertGreater(check["years_with_unserved_power"], 0)
        self.assertGreater(check["years_with_water_shortage"], 0)
        self.assertLess(check["lowest_public_care_pct"], 100)
        self.assertEqual(check["years_with_unknown_joint_access"], 24)
        with self.assertRaisesRegex(ValueError, "annual access"):
            assess(self.result | dict(programme_annual=self.result["programme_annual"][1:]))

    def test_lost_equipment_credit_is_replayed_and_repaid(self):
        t = transition_terms()
        t["policy"]["industry"]["line_bn"] = 0
        chosen, result, score, trials = plan(t)
        self.assertEqual(trials[0]["short_months"], 6)
        self.assertEqual(trials[0]["first_short"], "2028-04")
        self.assertEqual(chosen, self.terms)
        self.assertEqual(score["offer"], "Standard credit")
        self.assertTrue(score["settled"])
        self.assertEqual(result["national"], self.result["national"])

    def test_advances_settle_against_actual_receipts_and_enter_public_debt_once(self):
        t = transition_terms()
        t["policy"].update(remittance_lag=1)
        run = replay(**t)
        self.assertTrue(assess(run)["settled"])
        months = run["programme_monthly"]
        first, second = months[:2]
        amount = first["receipt_draw_m"]
        self.assertGreater(amount, 0)
        self.assertLessEqual(amount, first["oil_due_m"])
        self.assertEqual(first["oil_m"], 0)
        self.assertAlmostEqual(first["contingency_m"], 0)
        self.assertAlmostEqual(second["receipt_repaid_m"], amount)
        self.assertGreater(second["receipt_interest_m"], 0)
        self.assertAlmostEqual(second["oil_m"], first["oil_due_m"])
        self.assertAlmostEqual(sum(m["receipt_draw_m"] for m in months), amount)
        self.assertAlmostEqual(first["reserves_m"], self.result["programme_monthly"][0]["reserves_m"])
        for k in ("receipt_repaid_m", "receipt_interest_m", "bank_cash_m", "gross_borrowing_m"):
            changed = second | {k: second[k] + 1}
            with self.subTest(field=k), self.assertRaises(ValueError):
                verify_receipts([first, changed, *months[2:]])

    def test_no_export_no_collateral(self):
        from finance import treasury
        from types import SimpleNamespace

        d = SimpleNamespace(
            p=dict(credit_fraction=0, bank_inflow_m=0, annual_bank_loss=0, bank_net_limit_m=0),
            g=dict(oil=0, revenue=0, expense=0, interest=0),
            credit=0,
        )
        for liquid, security, expected in ((12, 0, 0), (0, 12, 0), (3, 10, 3), (20, 2, 2), (20, 20, 4)):
            state = dict(
                debt=0,
                arrears=0,
                fx=100,
                buffer=1,
                rate=0,
                bank_cash=liquid,
                maturing=0,
                prior_payments=0,
                prior_finance=0,
            )
            result = treasury(
                d,
                state,
                dict(oil=0, remittance=0),
                dict(purchases=0),
                dict(tax=0, impairment=0),
                appropriation=(0, 0, 5),
                receivable=security,
            )
            self.assertEqual(result.secured, expected)
            self.assertEqual(result.unpaid, 4 - expected)
            self.assertEqual(state["debt"], expected)
            self.assertEqual(state["bank_cash"], liquid - expected)
            self.assertEqual(state["fx"], 100)

    def test_standby_uses_the_import_invoice_and_requires_repayment(self):
        t = transition_terms()
        t["policy"]["industry"]["build_years"] = 4
        original = deepcopy(t)
        chosen, result, score, trials = plan(t)
        self.assertEqual(t, original)
        self.assertEqual(chosen, standby(t))
        self.assertEqual(score["offer"], "Invoice standby")
        self.assertTrue(score["timing_test_passed"])
        self.assertTrue(trials[0]["covered"])
        self.assertGreater(trials[0]["exposed_months"], 0)
        self.assertGreater(trials[1]["drawn_bn"], trials[0]["drawn_bn"])
        terms = chosen["policy"]["industry"]
        self.assertEqual(terms["line_bn"], terms["import_share"] * sum(terms["orders_bn"]))
        for m in result["programme_monthly"]:
            self.assertLessEqual(m["bridge_draw_m"], m["industrial_imports_m"] + 1e-6)
        self.assertAlmostEqual(result["national"][-1]["bridge_debt_bn"], 0)

    def test_delay_at_high_interest_can_need_standby_and_staging_together(self):
        t = transition_terms()
        t["policy"]["industry"].update(build_years=4, rate=0.09)
        chosen, result, score, trials = plan(t)
        self.assertEqual(score["offer"], "Invoice standby + staging")
        self.assertTrue(score["timing_test_passed"])
        self.assertTrue(all(b["exposed_months"] > 0 for b in trials[:-1]))
        self.assertEqual(chosen["policy"]["import_fallback"], t["policy"]["import_fallback"])
        self.assertLess(chosen["changes"]["invest"], t["changes"]["invest"])
        self.assertLess(trials[-1]["drawn_bn"], trials[1]["drawn_bn"])
        self.assertLess(trials[-1]["interest_paid_bn"], trials[1]["interest_paid_bn"])
        self.assertAlmostEqual(result["national"][-1]["bridge_debt_bn"], 0)

    def test_arrears_and_timing_are_not_a_household_payment(self):
        months = list(self.result["programme_monthly"])
        months[0] = months[0] | dict(opening_fx_m=0)
        score = assess(self.result | dict(programme_monthly=months))
        self.assertTrue(score["settled"])
        self.assertFalse(score["timing_test_passed"])
        months[-1] = months[-1] | dict(bridge_principal_arrears_m=1, bridge_debt_m=1)
        score = assess(self.result | dict(programme_monthly=months))
        self.assertTrue(score["covered"])
        self.assertFalse(score["bridges_repaid"])
        self.assertFalse(score["settled"])

    def test_full_care_need_is_distinct_from_the_budget_share(self):
        t = transition_terms()
        t["policy"]["service_plan"]["care_target"] = 1
        run = replay(**t)
        y = run["national"][-1]
        self.assertAlmostEqual(y["care_target_h"], y["care_need_h"])
        self.assertLess(y["care_target_share"], 1)
        self.assertLess(y["hdi_care_target"], self.result["national"][-1]["hdi_care_target"])
        for target in (0, -1, 2, True):
            t["policy"]["service_plan"]["care_target"] = target
            with self.assertRaises(ValueError):
                Policy(**t["policy"])
