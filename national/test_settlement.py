"""Contracts for the national comparison, including failures of the proposed guarantee."""

from collections import Counter, defaultdict
import json
from unittest import TestCase

from iraq.audit import verify_settlement
from iraq.life import compare
from iraq.life.catalogue import DATA, OPEN
from iraq.life.publish import OPTIONS


class Society(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = compare()
        cls.stop = compare(changes={"halt": 1})
        cls.steady = compare(changes={"oil": OPEN.oil})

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
        price = compare(future="oil-price")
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
        for m in self.stop["programme_monthly"]:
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
        private = compare(ownership=0)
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
        no_activity = compare(changes={"attend": 0})
        self.assertFalse(any(a["requested_m"] for a in no_activity["activities"]))
        self.assertEqual(
            [y["guarantee_due_m"] for y in self.base["programme_annual"]],
            [y["guarantee_due_m"] for y in no_activity["programme_annual"]],
        )

    def test_ledgers_with_local_input_replacement(self):
        result = compare(**json.loads((DATA.parent / "example.json").read_bytes()))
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
            self.assertAlmostEqual(
                a["cash"], a["guarantee_iqd"] / (a["price_index"] * 2000 * 1300 / 12 + 21250)
            )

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
