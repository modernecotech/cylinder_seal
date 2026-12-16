"""Regression tests for the international strategy review of cfb612f."""

import json
import unittest
from copy import deepcopy
from math import fsum
from unittest.mock import patch

from iraq.life import default_terms, international_terms, replay, wallet_terms
from iraq.life import markets
from iraq.life.catalogue import DATA
from iraq.life.trade import register


class InternationalMarkets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = international_terms()
        cls.plan = cls.terms["policy"]["international"]
        cls.run_data = replay(**cls.terms)
        cls.orders = cls.run_data["programme_buyer_orders"]

    def test_irrigation_proposal_cannot_copy_buyers_by_relabelling(self):
        offer = json.loads((DATA.parent / "example.json").read_text())["proposals"][0]
        a, b = [dict(offer, destination=d) for d in ("Market A", "Market B")]

        def outcome(proposals):
            r = replay(**(default_terms() | dict(proposals=proposals)))
            receipts = fsum(
                q["sold_bn"]
                for q in r["trade"]
                if q["year"] == 2050 and q["product"].startswith(offer["name"])
            )
            return receipts, r["national"][-1]["exports_bn"]

        first = outcome([a])
        self.assertGreater(first[0], 0)
        self.assertEqual(first, outcome([a, b]))
        with self.assertRaises(ValueError):
            register([a, dict(b, pool=8)])
        with self.assertRaises(ValueError):
            register([a, dict(b, buyer_id="B")])
        different = outcome(
            [dict(a, buyer_id="A", evidence="list A"), dict(b, buyer_id="B", evidence="list B")]
        )
        self.assertGreater(different[0], first[0])

    def test_duplicate_reseller_and_conflicting_evidence(self):
        plan = deepcopy(self.plan)
        customers = plan["buyers"]
        customers.append(dict(customers[0], destination="Transit", distributor="Reseller"))
        markets.validate(plan)
        self.assertEqual(list(markets.customers(plan)), self.plan["buyers"])
        customers[-1]["id"] = "other"
        with self.assertRaisesRegex(ValueError, "overlapping"):
            markets.validate(plan)

    def test_funded_no_response_earns_nothing(self):
        terms = international_terms()
        terms["policy"]["international"]["response"] = 0
        r = replay(**terms)
        self.assertTrue(any(x["foreign_usd_m"] > 0 for x in r["programme_market_work"]))
        self.assertFalse(any(x["collected_bn"] for x in r["programme_buyer_orders"]))
        self.assertFalse(any(x["credited_bn"] for x in r["programme_market_attribution"]))

    def test_receipts_capacity_and_lag(self):
        self.assertEqual(len(self.orders), 24 * 9)
        self.assertTrue(any(q["lost_capacity_bn"] > 0 for q in self.orders))
        self.assertTrue(any(q["repeat_collected_bn"] > 0 for q in self.orders))
        for q in self.orders:
            if q["funded_share"] == 0:
                self.assertEqual(q["trial_order_units"], 0)
            self.assertLessEqual(q["paid_units"] * q["landed"], q["budget_m"] * 1e6 + 1e-6)
        credits = self.run_data["programme_market_attribution"]
        self.assertAlmostEqual(
            fsum(c["credited_bn"] for c in credits), fsum(q["collected_bn"] for q in self.orders)
        )

    def test_returns_and_unpaid_sales_cannot_renew(self):
        terms = international_terms()
        for i, b in enumerate(terms["policy"]["international"]["buyers"]):
            b.update({"collection": 0} if i % 2 else {"returns": 1})
        r = replay(**terms)
        orders = r["programme_buyer_orders"]
        self.assertGreater(sum(q["unpaid_bn"] for q in orders), 0)
        self.assertGreater(sum(q["returned_bn"] for q in orders), 0)
        self.assertGreater(sum(q["imports_bn"] for q in orders), 0)
        self.assertEqual(sum(q["collected_bn"] + q["repeat_bn"] for q in orders), 0)

    def test_reject_inflated_attribution(self):
        original = markets.verify

        def inflated(result, *args):
            result["market_attribution"][-1]["credited_bn"] += 1
            original(result, *args)

        with (
            patch.object(markets, "verify", inflated),
            self.assertRaisesRegex(ValueError, "share of invoice"),
        ):
            replay(**self.terms)

    def test_price_access_and_duties(self):
        terms = deepcopy(self.plan)
        b = terms["buyers"][0]

        def quote():
            markets.validate(terms)
            model = markets.Relationships(terms)
            model.funded[b["project"], 2049] = 1
            return model.quote(b["product"], 2050, 1, True)[1][0]

        original = quote()
        self.assertEqual(original["avoided_duty_per_unit"], 0)
        b.update(duty=0.10, utilisation=0.5)
        self.assertAlmostEqual(quote()["duty"], 0.1)
        b.update(origin_verified=True)
        self.assertAlmostEqual(quote()["duty"], 0.05)
        b.update(price=20, testing=2, delay=1)
        self.assertLess(quote()["trial_order_units"], original["trial_order_units"])
        b.update(permitted=False)
        self.assertEqual(quote()["order_bn"], 0)
        terms["buyers"][1].update(duty=0.1)
        with self.assertRaisesRegex(ValueError, "service"):
            quote()

    def test_open_wallet_can_buy_imports_choose_service_or_decline(self):
        terms = wallet_terms()
        trial = terms["policy"]["open_wallet"]
        for choice in ("foreign", "home", "decline"):
            if choice == "home":
                trial["home"].update(maintenance=0)
            if choice == "decline":
                trial["willingness"] = 1
            self.assertEqual(markets.wallet_choice(trial), choice)
            months = replay(**terms)["programme_monthly"]
            self.assertGreater(sum(m["wallet_paid_m"] for m in months), 0)
            self.assertEqual(any(m["wallet_import_paid_m"] for m in months), choice == "foreign")
            self.assertEqual(any(m["wallet_declined_m"] for m in months), choice == "decline")
            self.assertEqual(
                [x["wallet_paid_m"] for x in months[1:]], [x["wallet_due_m"] for x in months[:-1]]
            )

    def test_launch_uses_installed_capacity_without_looking_ahead(self):
        terms = international_terms()
        terms["policy"]["international"]["wait_for_capacity"] = True
        r = replay(**terms)
        work = r["programme_market_work"]
        deferred = [x for x in work if x["decision"] == "await capacity"]
        self.assertTrue(deferred)
        self.assertFalse(any(x["foreign_usd_m"] or x["domestic_iqd_m"] for x in deferred))
        self.assertTrue(any(x["collected_bn"] for x in r["programme_buyer_orders"]))
        for year in range(2027, 2051):
            ready = {
                f["product"]
                for f in r["trade"]
                if f["year"] == year and f["capacity_bn"] and f["input_permission"]
            }
            permitted = {b["project"] for b in self.plan["buyers"] if b["product"] in ready}
            self.assertTrue(
                all(x["project"] in permitted for x in work if x["year"] == year and x["funded_share"])
            )
