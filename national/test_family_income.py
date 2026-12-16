"""Household orders, issuer liabilities and the supply remaining after public contracts."""

from unittest import TestCase

from iraq.audit import verify_claims, verify_deliveries, verify_family, verify_settlement
from iraq.life import competitive_terms, family_terms, replay
from iraq.life.issuance import Issuer
from iraq.life.publish import OPTIONS, TESTS, evaluate
from iraq.life.settlement import Policy


class FamilyOrders(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = family_terms()
        cls.run_data = replay(**cls.terms)
        cls.months = cls.run_data["programme_monthly"]

    def test_scenario_and_invalid_rules(self):
        self.assertEqual(self.terms["changes"], TESTS["familyIncome"][1])
        self.assertEqual(self.terms["policy"], OPTIONS["familyIncome"]["policy"])
        self.assertNotIn("family_orders", competitive_terms()["policy"])
        for changes in (dict(family_orders=-1), dict(family_orders=float("nan")),
                        dict(family_return=1.1), dict(family_tooling=2), dict(monthly_iqd=50000),
                        dict(issue_mode="treasury"), dict(monetary_rule="fixed")):
            with self.assertRaises(ValueError):
                Policy(**(self.terms["policy"] | changes))

    def test_current_coverage_needs_no_discount_from_paid_work(self):
        first = self.run_data["programme_annual"][0]
        self.assertGreater(first["cash_failed_people"], 0)
        for h in self.run_data["programme_statements"]:
            self.assertAlmostEqual(h["entitlement_iqd"], h["required_iqd"])
            self.assertAlmostEqual(h["no_earnings_gap_iqd"],
                                   max(0, h["entitlement_iqd"] - h["guaranteed_iqd"]))
            self.assertAlmostEqual(h["issued_iqd"], h["guaranteed_iqd"] + h["family_iqd"]
                                   + h["care_catchup_iqd"] + h["base_catchup_iqd"])
            if h["group"] != "Care or disability example":
                self.assertEqual(h["care_catchup_iqd"], 0)

    def test_claims_first_and_equal_treatment(self):
        self.assertTrue(any(m["claim_issue_m"] > 0 for m in self.months))
        self.assertAlmostEqual(self.months[-1]["guarantee_arrears_m"], 0)
        self.assertGreater(self.months[-1]["family_issue_m"], 0)
        for m in self.months:
            if m["family_issue_m"] > 1e-7:
                self.assertAlmostEqual(m["guarantee_arrears_m"], 0)
                self.assertAlmostEqual(m["physical_gap_m"], 0)
        statements = self.run_data["programme_statements"]
        self.assertTrue(any(h["care_catchup_iqd"] > 0 for h in statements))
        group = [h for h in statements if h["year"] == 2050 and h["month"] == 12]
        self.assertGreater(len(group), 1)
        for h in group:
            self.assertAlmostEqual(h["family_iqd"], group[0]["family_iqd"])
        bad = [dict(h) for h in statements]
        next(h for h in bad if h["base_catchup_iqd"] > 0)["base_catchup_iqd"] += 1
        with self.assertRaises(ValueError):
            verify_claims(dict(claims=self.run_data["programme_claims"], statements=bad,
                               monthly=self.months), 1300)

    def test_supply_failure_and_opt_out(self):
        terms = family_terms()
        terms["policy"]["ready_share"] = 0
        unavailable = replay(**terms)["programme_monthly"]
        self.assertTrue(any(m["family_orders_m"] > 0 for m in unavailable))
        self.assertFalse(any(m["issued_m"] for m in unavailable))
        self.assertGreater(unavailable[-1]["guarantee_arrears_m"], 0)
        declined = replay(**family_terms(0))["programme_monthly"]
        self.assertTrue(any(m["claim_issue_m"] > 0 for m in declined))
        self.assertFalse(any(m["family_issue_m"] for m in declined))

    def test_cannot_reissue_or_cross_supply_categories(self):
        book = Issuer()
        book.open_year(1, None)
        book.wants = [1] + [0] * 9
        book.supply = [0.25, 0.75] + [0] * 8
        row = dict(guarantee_due_m=100, retired_m=0, retail_price=2, ready_fraction=1)
        pay = lambda *args: None  # noqa: E731
        book.clear(1, Policy(monthly_iqd=None), pay, row, 220, 0)
        book.expand(1, pay, row, 170, 6, 500)
        self.assertAlmostEqual(row["current_issue_m"], 100)
        self.assertAlmostEqual(row["claim_issue_m"], 6)
        self.assertAlmostEqual(row["family_issue_m"], 4)
        self.assertAlmostEqual(row["additional_local_m"], 55)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            book.expand(1, pay, row, 170, 6, 500)

    def test_redemption_does_not_draw_down_savings_or_recycle_its_own_issue(self):
        unreturned = replay(**family_terms(redemption=0))["programme_monthly"]
        self.assertLess(self.months[-1]["issue_stock_m"], unreturned[-1]["issue_stock_m"])
        for m in self.months:
            self.assertLessEqual(m["family_retired_m"], m["family_retained_m"])
            self.assertLessEqual(m["family_retired_m"] + m["public_retired_m"]
                                 + m["tracked_wages_m"] + m["tracked_open_m"],
                                 m["issue_open_m"] + 1e-6)
            self.assertAlmostEqual(m["issue_open_m"] + m["issued_m"] - m["retired_m"],
                                   m["issue_stock_m"])

    def test_family_tooling_is_paid_and_opens_next_year(self):
        control = replay(**family_terms(adapt=False))
        redirected = 0
        previous = {}
        for y in self.run_data["national"][1:]:
            rows = [r for r in self.run_data["uses"]
                    if r["year"] == y["year"] and r["payer"] == "household"]
            self.assertEqual(len(rows), 10)
            targeted = sum(r["targeted_tooling_bn"] for r in rows)
            self.assertLessEqual(targeted + y["plant_paid_bn"] + y.get("dedicated_bn", 0),
                                 y["tooling_bn"] + 1e-7)
            for r in rows:
                extra = r["family_tooling_bn"]
                if extra > 0:
                    self.assertLess(y["year"], 2050)
                    self.assertGreater(r["family_short_bn"], 0)
                    self.assertLessEqual(extra, r["family_short_bn"] + 1e-7)
                redirected += extra
                if previous:
                    self.assertAlmostEqual(r["supply_share"], previous[r["category"]])
            previous = {r["category"]: r["next_supply_share"] for r in rows}
        self.assertGreater(redirected, 0)

        def shortfall(run):
            return sum(r["family_short_bn"] for r in run["uses"]
                       if r["payer"] == "household" and r["year"] == 2050)

        self.assertLess(shortfall(self.run_data), shortfall(control))
        field = "annual_household_use_per_resident_usd"
        self.assertGreater(self.run_data["national"][-1][field], control["national"][-1][field])

    def test_published_rows_and_tampering(self):
        years, report = evaluate(("fall1", "familyIncome"))
        previous = (0, 0)
        for i, row in enumerate(report["annual"]):
            months = report["monthly"][12*i:12*(i+1)]
            previous = verify_family(months, row["population"], 1, 1, previous)
        prior = report["annual"][-2]
        year = years[-1][0]
        rows = [r for r in years[-1][3] if r["payer"] == "household"]
        supply = [r["next_supply_share"] for r in years[-2][3] if r["payer"] == "household"]
        verify_deliveries(rows, months, supply, year, family=True, adapt=True)
        for change in (dict(further_issue_bn=0), dict(family_tooling_bn=1)):
            with self.assertRaises(ValueError):
                verify_deliveries([rows[0] | change, *rows[1:]], months,
                                  supply, year, family=True, adapt=True)
        args = (prior["reserves"], prior["oil_due_m"], prior["guarantee_arrears_m"],
                prior["issue_stock_m"], prior["tracked_saved_m"], prior["retail_index"])
        verify_settlement(year, row, months, *args)
        for field in ("family_retired_m", "family_issue_m", "claim_issue_m", "family_sales_tax_m"):
            with self.assertRaises(ValueError):
                verify_settlement(year, row, [months[0] | {field: 1e10}, *months[1:]], *args)
