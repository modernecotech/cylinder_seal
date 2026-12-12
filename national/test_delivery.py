"""Behaviour tests with actual ledger postings, resource allocations and cohorts."""

import unittest
from collections import Counter
from math import fsum

from inputs.transition import check_operator, check_shortage
from model import Data, simulate


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Data()
        cls.funded = simulate(cls.data, "Mixed", "Funded transition")
        cls.late = simulate(cls.data, "Mixed", "Supplier delay")

    def test_original_severe_loss_counterexample(self):
        d = Data()
        normal = simulate(d, "Mixed", "Central")
        d.t["grid_loss"] = 0.95
        shock = simulate(d, "Mixed", "Central")
        check_shortage(normal["annual"][0], shock["annual"][0])
        self.assertEqual(shock["annual"][0]["ai_users"], 0)
        for case in (shock, self.funded):
            for r in case["monthly"]:
                used = r["ai_gwh"] + r["production_gwh"] + r["essential_gwh"]
                self.assertLessEqual(used, r["reserved_gwh"] + 1e-6)
                self.assertLessEqual(used, r["served_gwh"] + 1e-6)
            for r in case["annual"]:
                self.assertAlmostEqual(
                    r["ai_power"], fsum(m["ai_gwh"] for m in case["monthly"] if m["year"] == r["year"])
                )

    def test_delays_change_service_and_settlement(self):
        before = self.funded["annual"][0]
        after = self.late["annual"][0]
        self.assertAlmostEqual(before["contract"], after["contract"])
        self.assertLess(after["employment"], before["employment"])
        self.assertLess(after["nonfarm_sales"], before["nonfarm_sales"])
        self.assertGreater(after["maintenance_deferred"], before["maintenance_deferred"])
        self.assertGreater(sum(y["draw"] for y in self.late["annual"]), 0)
        for y in self.late["annual"]:
            months = [r for r in self.late["monthly"] if r["year"] == y["year"]]
            self.assertAlmostEqual(sum(m["contract_paid_m"] for m in months), y["contract"])
            self.assertAlmostEqual(months[-1]["supplier_receivable_m"], 0)
            self.assertAlmostEqual(
                sum(
                    y[k]
                    for k in ("committed", "legacy", "protection", "overlap", "training", "contract")
                ),
                y["ceiling"],
            )

    def test_renewal_rollforward_takeback_and_no_future_cash(self):
        funds, reserves = Counter(), Counter()
        for row in self.funded["firms"]:
            k = row["id"]
            check_operator(row)
            self.assertAlmostEqual(funds[k], row["opening_fund"])
            self.assertAlmostEqual(reserves[k], row["opening_reserve"])
            funds[k] += row["renewal_deposit"] - row["renewal_paid"]
            reserves[k] += row["reserve"] - row["draw"]
            self.assertAlmostEqual(
                row["renewal_due"], row["renewal_paid"] + row["public_renewal"] + row["lapsed"]
            )
        years = self.funded["annual"]
        self.assertGreater(years[5]["renewal_due"], 0)
        self.assertAlmostEqual(years[5]["renewal_due"], years[5]["renewal"])
        self.assertGreater(sum(r["lapsed"] for r in years), 0)
        self.assertAlmostEqual(sum(funds.values()), years[-1]["fund"])
        self.assertGreater(sum(r["substitute"] for r in years), 0)
        for r in self.funded["retirements"]:
            self.assertLessEqual(r["cost_m"], r["prepaid_m"] + 1e-7)
            self.assertAlmostEqual(r["substitute_t"] + r["reject_t"], r["retired_t"])
            if r["substitute_t"]:
                self.assertIn(r["id"], ("pet", "hdpe"))
                self.assertEqual(r["buyer"], r["id"])

    def test_unfunded_firm_stops(self):
        result = simulate(self.data, "Cooling", "Central")
        firms = [s for s in result["firms"] if s["operating_gap"] > 0]
        self.assertTrue(firms)
        for r in firms:
            self.assertEqual(r["activity"], 0)
            self.assertEqual(r["fee"] + r["wages"] + r["comfort"], 0)
        self.assertGreater(self.funded["annual"][0]["usable_hours_m2"], 0)
        self.assertTrue(all(x["dividend"] == 0 for x in self.funded["annual"]))

    def test_bank_and_household_limits(self):
        data = Data()
        data.p.update(bank_opening_m=0, bank_inflow_m=500, household_savings_m=0)
        limited = simulate(data, "Mixed", "Central")
        self.assertEqual(limited["annual"][0]["committed"], 0)
        self.assertGreater(limited["annual"][0]["arrears"], 0)
        self.assertFalse(any(t["payer"] == "unidentified" for t in limited["transactions"]))
        for r in limited["monthly"]:
            self.assertGreaterEqual(r["bank_cash_m"], 0)
            self.assertAlmostEqual(
                r["bank_open_m"] + r["bank_funding_m"] + r["repaid_credit_m"] + r["principal_m"],
                r["bank_cash_m"] + r["bank_loss_m"] + r["new_credit_m"] + r["gross_borrowing_m"],
            )
            self.assertEqual(r["savings_draw_m"], 0)
            self.assertEqual(r["unmet_survey_m"], r["household_gap_m"])
        for y in self.funded["annual"]:
            groups = [r for r in self.funded["households"] if r["year"] == y["year"]]
            self.assertAlmostEqual(
                y["actual_spending"], sum(r["people"] * r["actual_usd_person"] for r in groups) / 1e6
            )
            self.assertAlmostEqual(
                y["household_gap"], sum(r["people"] * r["unmet_usd_person"] for r in groups) / 1e6
            )

    def test_payer_threshold_and_care_funding(self):
        rows = self.funded["tasks"]
        self.assertTrue(any(r["users"] for r in rows))
        self.assertTrue(any(not r["admitted"] for r in rows))
        for r in rows:
            if not r["admitted"]:
                self.assertEqual(r["users"], 0)
            self.assertGreaterEqual(r["net_payer_m"], -1e-7)
        self.assertGreater(self.funded["annual"][5]["ai_renewal"], 0)
        care = self.funded["households"][3]
        self.assertAlmostEqual(care["unassisted_gain_usd"], -40)
        self.assertGreater(care["work_gain_usd"], 0)
        self.assertLessEqual(
            care["supported_places"] * care["care_grant_usd"] / 1e6,
            self.funded["annual"][0]["protection"] * 0.2,
        )

    def test_earlier_ai_incentives_and_new_metered_costs(self):
        held = simulate(self.data, "Mixed", "Earlier AI terms")
        self.assertTrue(all(not r["admitted"] for r in held["tasks"]))
        self.assertEqual(sum(r["ai_cost"] for r in held["annual"]), 0)
        for r in self.funded["firms"]:
            self.assertAlmostEqual(
                r["cash_cost"],
                r["wages"] + r["upkeep"] + r["utility"] + r["commission"] + r["credit_service"],
            )

    def test_bank_fund_and_escrow_balances_rebuild_from_postings(self):
        cash = Counter()
        for year in self.late["annual"]:
            for r in self.late["transactions"]:
                if r["year"] != year["year"]:
                    continue
                cash[r["recipient"]] += r["usd_m"]
                cash[r["payer"]] -= r["usd_m"]
            for account, field in (
                ("replacement fund", "fund"),
                ("host renewal fund", "ai_reserve"),
                ("operating reserves", "operating_reserve"),
            ):
                self.assertAlmostEqual(cash[account], year[field], places=5)
            self.assertAlmostEqual(cash["supplier escrow"], 0)
            regions = [r for r in self.late["regions"] if r["year"] == year["year"]]
            self.assertAlmostEqual(
                sum(r["regional_own_m"] for r in regions), self.data.p["kri_local_revenue_m"]
            )
            self.assertAlmostEqual(sum(r["contract_m"] for r in regions), year["contract"])

    def test_replace_first_uses_same_limits_and_reports_residual(self):
        priority = simulate(self.data, "Mixed", "Renewal first")
        original = self.funded["annual"]
        renewed = priority["annual"]
        self.assertEqual(sum(y["ceiling"] for y in renewed), sum(y["ceiling"] for y in original))
        self.assertLess(sum(y["lapsed"] for y in renewed), sum(y["lapsed"] for y in original))
        self.assertGreater(sum(y["lapsed"] for y in renewed), 0)
        for y in renewed:
            rows = [a for a in priority["applications"] if a["year"] == y["year"]]
            self.assertLessEqual(sum(a["fx"] for a in rows), self.data.p["fx_cap_m"] + 1e-6)
            self.assertAlmostEqual(y["renewal_due"], y["renewal"] + y["public_renewal"] + y["lapsed"])
