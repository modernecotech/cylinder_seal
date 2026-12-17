"""Do extra customers cover incremental foreign bills without losing ordinary demand?"""

from collections import defaultdict
from copy import deepcopy
from math import fsum
from unittest import TestCase
from unittest.mock import patch

from iraq.life import default_terms, markets, outreach_terms, replay
from iraq.life.outreach import compare, routes
from iraq.life.security import assess


class Outreach(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = outreach_terms()
        cls.plan = cls.terms["policy"]["international"]
        cls.run_data = replay(**cls.terms)

    def test_no_programme_leaves_the_ordinary_market_open(self):
        off = deepcopy(self.terms)
        off["policy"]["international"]["fund"] = False
        control = replay(**off)
        standard = replay(**default_terms())
        for a, b in zip(control["national"], standard["national"], strict=True):
            self.assertEqual({k: a[k] for k in b}, b)
        for a, b in zip(control["trade"], standard["trade"], strict=True):
            for k in ("sold_bn", "repeat_bn", "capacity_bn", "investment_bn", "fees_bn"):
                self.assertEqual(a[k], b[k])
        self.assertFalse(any(m["market_fx_m"] for m in control["programme_monthly"]))

    def test_recruit_once_outside_the_ordinary_funnel(self):
        self.assertEqual(len(self.plan["projects"]), 11)
        self.assertEqual(len(self.run_data["programme_buyer_orders"]), 26 * 24)
        terms = {b["id"]: b for b in self.plan["buyers"]}
        buyers = defaultdict(float)
        budgets = defaultdict(float)
        for q in self.run_data["programme_buyer_orders"]:
            k = q["buyer_id"]
            b = terms[k]
            self.assertAlmostEqual(q["previously_acquired"], buyers[k])
            buyers[k] += q["first_collected_bn"] * 1e9 / (b["price"] * b["trial_units"])
            self.assertLessEqual(buyers[k], b["buyers"] + 1e-6)
            budgets[q["product"], q["year"]] += q["budget_m"] / 1000
        for v in self.run_data["trade"]:
            key = v["product"], v["year"]
            if key in budgets:
                total = budgets[key] + v["reached_bn"] + v["generic_repeat_bn"]
                self.assertLessEqual(total, v["buyer_pool_bn"] + 1e-8)
        self.assertTrue(assess(self.run_data)["settled"])

    def test_renew_only_from_paid_margin_and_deliveries(self):
        plans = self.run_data["programme_market_plans"]
        rows = [p for p in plans if p["decision"] == "follow-up"]
        self.assertTrue(rows)
        for p in rows:
            self.assertAlmostEqual(
                p["next_bid_m"],
                min(p["contact_room_m"], 0.5 * p["retained_margin_m"] * p["delivery_share"]),
            )
        for key in ("response", "collection"):
            t = deepcopy(self.terms)
            plan = t["policy"]["international"]
            if key == "response":
                plan[key] = 0
            else:
                for b in plan["buyers"]:
                    b[key] = 0
            result = replay(**t)
            self.assertGreater(fsum(x["market_fx_m"] for x in result["programme_monthly"]), 0)
            self.assertFalse(
                any(
                    p["collected_m"] or p["decision"] == "follow-up"
                    for p in result["programme_market_plans"]
                )
            )

    def test_reject_inflated_forward_bid(self):
        original = markets.verify

        def corrupt(result, *args):
            result["market_plans"][0]["next_bid_m"] += 1
            original(result, *args)

        with (
            patch.object(markets, "verify", corrupt),
            self.assertRaisesRegex(ValueError, "follow-up bid"),
        ):
            replay(**self.terms)

    def test_partner_evidence_has_no_reused_trade_line(self):
        goods = [(r["code"], r["hs"]) for r in routes() if r["hs"]]
        self.assertEqual(len(set(goods)), 9)
        self.assertEqual(len(goods), len(set(goods)))
        bad = deepcopy(self.plan)
        bad["reinvestment"] = 1.1
        with self.assertRaises(ValueError):
            markets.validate(bad)

    def test_import_compression_is_not_export_coverage(self):
        base = dict(
            exports_bn=100,
            fees_bn=5,
            inputs_bn=5,
            retained_noncrude_bn=90,
            consumer_imports_bn=20,
            other_imports_bn=50,
            balance_bn=20,
            closing_fx_bn=10,
            investment_bn=20,
            household_bn=50,
        )
        compressed = base | dict(
            exports_bn=90,
            retained_noncrude_bn=80,
            consumer_imports_bn=25,
            other_imports_bn=30,
            balance_bn=25,
        )
        result = compare(compressed, base, base)
        self.assertGreater(result["balance_change_bn"], 0)
        self.assertFalse(result["covers_all"])
        self.assertEqual(result["household_gap_bn"], 15)
        with self.assertRaises(ValueError):
            compare(compressed | dict(fees_bn=10), base, base)
