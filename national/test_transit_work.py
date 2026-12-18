"""A paid transit invoice and the extra processing invoice have different owners and costs."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.life import crossroads, gateway_terms, replay
from iraq.life.freedom import capabilities
from iraq.life.settlement import Policy
from iraq.life.transit_work import Processing, quote, terms


class OrderTest(TestCase):
    def test_duplicate_job_or_unknown_route_is_not_a_new_customer(self):
        with self.assertRaises(ValueError):
            Policy(**gateway_terms()["policy"], transit_work=terms())
        for change in (dict(offer="Existing"), dict(book="unknown"), dict(book="European machinery"),
                       dict(transfer_h=1000), dict(fit=1.1), dict(parts_usd=-1), dict(renew=-.1),
                       dict(capital_usd=0), dict(booking_usd=float("nan"))):
            r = terms()
            r["lines"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                Processing(r, crossroads.terms(), ["existing"])

    def test_quote_credits_only_concurrent_time(self):
        line, lane = terms()["lines"][0], crossroads.terms()["lanes"][0]
        queue = quote(line, lane, False)
        booking = quote(line, lane, True)
        self.assertEqual(queue["cost_usd"], 460+19*9)
        self.assertEqual(booking["cost_usd"], 460+24+9)
        self.assertLess(queue["saving_usd"], 0)
        self.assertGreater(booking["saving_usd"], 0)
        self.assertEqual(quote(line | dict(transfer_h=20), lane, True)["added_h"], 0)

    def test_prioritise_paid_returns_and_match_new_orders_to_paid_new_loads(self):
        freight = crossroads.terms()
        s = terms()
        b = Processing(s, freight, [])
        b.freight = crossroads.Freight(freight)
        name = s["lines"][0]["offer"]
        # The first freight booking can buy processing without a prior introduction.
        first = b.bid(name, 2027, 0)
        self.assertGreater(first["demand_bn"], 0)
        b.arrive(2027, dict(delivered_bn=.01, sold_bn=0, inputs_bn=0, repeat_bn=0))
        self.assertEqual(b.match(name, first), 0)
        self.assertFalse(b.freight.previous)
        b.freight.previous["Gulf produce"] = 100
        pending = b.bid(name, 2027, 1)
        receipts = freight["fee"]*50/1e9
        b.arrive(2027, dict(delivered_bn=.01, sold_bn=receipts, inputs_bn=0, repeat_bn=receipts))
        self.assertAlmostEqual(b.match(name, pending)*1e9/484, 50*.45)
        self.assertAlmostEqual(pending["repeat_bn"]*1e9/484, 50*.45)
        self.assertEqual(b.freight.previous, {"Gulf produce": 100})

    def test_new_shipper_can_buy_but_unpaid_freight_cannot_support_new_equipment(self):
        b = Processing(terms(), crossroads.terms(), [])
        b.freight = crossroads.Freight(crossroads.terms())
        name = next(iter(b.lines))
        b.arrive(2027, dict(delivered_bn=.01, sold_bn=0, inputs_bn=0, repeat_bn=0))
        self.assertGreater(b.bid(name, 2028, 0)["demand_bn"], 0)
        self.assertEqual(b.bid(name, 2028, 0, planning=True)["demand_bn"], 0)
        b.arrive(2027, dict(delivered_bn=.01, sold_bn=.005, inputs_bn=0, repeat_bn=0))
        future = b.bid(name, 2028, 0, planning=True)
        self.assertGreater(future["demand_bn"], 0)
        self.assertAlmostEqual(future["bids_bn"], .005/1250*.45*484)
        self.assertEqual(future["repeat_bn"], 0)

    def test_timing_and_price_are_separate_choices(self):
        for change in (dict(first_load=False), dict(shared_terminal=True), dict(first_bid=2031),
                       dict(book_ahead=False)):
            s = terms() | change
            b = Processing(s, crossroads.terms(), [])
            b.freight = crossroads.Freight(crossroads.terms())
            self.assertEqual(b.bid(s["lines"][0]["offer"], 2027, 0)["demand_bn"], 0)


class NationalTest(TestCase):
    @classmethod
    def setUpClass(cls):
        t = gateway_terms()
        p = cls.policy = t["policy"]
        p.update(freight=crossroads.terms(), transit_work=terms() | dict(shared_terminal=True),
                 collection=.97, default_year=2044)
        p["service_push"]["match_bids"] = True
        p["gateway"]["train_ahead"] = True
        cls.r = replay(**t)

    def test_every_service_has_a_load_a_crew_and_a_settled_invoice(self):
        r = self.r
        self.assertEqual(len(r["programme_monthly"]), 288)
        jobs = r["programme_transit_work"]
        self.assertEqual(len(jobs), 144)
        capabilities(r["programme_gateway_lines"], r["programme_gateway_works"])
        loads = {(v["year"], v["book"]): v for v in r["programme_freight"]}
        rail = min(y for (y, _), v in loads.items() if v["mode"] == "rail" and v["paid_loads"])
        lines = {(q["year"], q["product"]): q for q in r["programme_gateway_lines"]}
        self.assertGreater(fsum(q["sold_bn"] for q in jobs), 0)
        self.assertTrue(any(q["delivered"] > q["paid"]+1e-6 for q in jobs))
        for q in jobs:
            y = q["year"]
            if y <= rail:
                self.assertEqual(q["investment_bn"]+q["sold_bn"], 0)
            self.assertLessEqual(q["delivered"], loads[y, q["book"]]["paid_loads"]+1e-6)
            self.assertLessEqual(q["repeat_paid"], loads[y, q["book"]]["repeat_paid"]+1e-6)
            v = lines[y, q["offer"]]
            self.assertAlmostEqual(q["sold_bn"], q["paid"]*q["fee_usd"]/1e9)
            self.assertAlmostEqual(q["sold_bn"], v["receipts_bn"])
            self.assertAlmostEqual(q["direct_value_bn"]+q["domestic_parts_bn"], v["net_fx_bn"])
            self.assertLessEqual(q["delivered"]*q["fee_usd"]/1e9,
                                 v["requested_bn"]-v["skills_gap_bn"]-v["network_gap_bn"]+1e-7)

    def test_reconciliation_rejects_second_receipt_or_missing_delivery(self):
        b = Processing(self.policy["transit_work"], self.policy["freight"], [])
        b.rows = deepcopy(self.r["programme_transit_work"])
        years = [(y, None, {a["product"]: a for a in self.r["trade"] if a["year"] == y["year"]})
                 for y in self.r["national"]]
        args = years, self.r["programme_freight"], self.policy["sourcing"]
        b.verify(*args)
        for k in ("paid", "delivered", "direct_value_bn", "buyer_saving_bn", "repeat_paid"):
            prior = b.rows[-1][k]
            b.rows[-1][k] += 10
            with self.subTest(k=k), self.assertRaises(ValueError):
                b.verify(*args)
            b.rows[-1][k] = prior
