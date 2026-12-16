"""Check the visitor programme against paid orders, optional travel and national settlement."""

from math import fsum
from unittest import TestCase

from iraq.life import early_terms, investment_schedule, replay, service_terms
from iraq.life.catalogue import PRODUCTS
from iraq.life.settlement import Policy
from iraq.life.visitors import CHANNELS, ROUTES, TRAVEL, Visitors, allocate
from iraq.planning import RATE, build, by_year, export_register


class VisitorEconomy(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = service_terms()
        cls.run_data = replay(**cls.terms)
        cls.visits = by_year(cls.run_data["programme_visitor_routes"])
        cls.markets = by_year(cls.run_data["trade"])
        cls.years = cls.run_data["national"][1:]

    def test_public_settings_and_no_catalogue_mutation(self):
        from iraq.life.publish import OPTIONS, TESTS

        self.assertEqual(self.terms["policy"], OPTIONS["servicePush"]["policy"])
        self.assertEqual(self.terms["changes"], TESTS["servicePush"][1])
        self.assertNotIn("service_push", early_terms()["policy"])
        self.assertTrue(all("channel_pct" not in p and "visitor_limit_bn" not in p for p in PRODUCTS))
        for key, bad in (("occupancy", 0), ("product_share", 0.99), ("build_years", 2.5),
                         ("cost_factor", 0), ("visitor_share", -1), ("response", 1.1)):
            with self.assertRaises(ValueError):
                rule = self.terms["policy"]
                Policy(**(rule | {"service_push": rule["service_push"] | {key: bad}}))

    def test_funded_construction_and_one_export_receipt(self):
        self.assertGreater(self.years[0]["travel_investment_bn"], 0)
        self.assertGreater(self.years[3]["travel_sales_bn"], 0)
        for y in self.years:
            year = y["year"]
            routes = self.visits[year]
            self.assertEqual(len(routes), 9)
            if year < 2030:
                self.assertEqual(y["travel_rooms"], 0)
                self.assertEqual(y["travel_sales_bn"], 0)
            self.assertAlmostEqual(y["travel_rooms"], fsum(
                r["room_starts"] for r in self.run_data["programme_visitor_routes"]
                if r["due_year"] <= year
            ))
            sales = fsum(r["sales_bn"] for r in routes)
            self.assertAlmostEqual(y["travel_sales_bn"], sales)
            self.assertLessEqual(y["visitor_bn"], sales * 0.12 + 1e-8)
            self.assertAlmostEqual(y["exports_bn"], y["legacy_bn"] + y["programme_exports_bn"]
                                   + fsum(v["sold_bn"] for v in self.markets[year]))
            for spec, row in zip(ROUTES, routes, strict=True):
                self.assertAlmostEqual(row["trips"] * spec.price / 1e9, row["sales_bn"])
                self.assertLessEqual(row["trips"], spec.limit + 1e-6)
                self.assertLessEqual(row["available_trips"], spec.limit + 1e-6)
                self.assertAlmostEqual(row["trips"] * spec.nights, row["guest_nights"])

    def test_no_visitors_without_customers(self):
        terms = service_terms()
        terms["policy"]["service_push"]["demand_factor"] = 0
        test = replay(**terms)
        for y in test["national"][1:]:
            self.assertEqual(y["travel_investment_bn"], 0)
            self.assertEqual(y["travel_sales_bn"], 0)
            self.assertEqual(y["visitor_bn"], 0)

    def test_nonpayment_cannot_fund_repeats(self):
        policy = dict(peak_capacity_share=0.4, resident_reservation=0.2)
        v = Visitors(self.terms["policy"]["service_push"], policy, 4)
        booked, _ = v.book(dict(demand_bn=20, repeat_bn=0), 10, 1)
        self.assertGreater(booked, 0)
        flow = dict(delivered_bn=booked, sold_bn=0)
        v.settle(flow)
        self.assertGreater(flow["visitor_trips_m"], 0)
        self.assertEqual(sum(v.previous.values()), 0)
        self.assertEqual(flow["repeat_bn"], 0)
        for r in v.current:
            self.assertLessEqual(r["peak_bookings"], 0.32 * r["available_trips"] + 1e-6)

    def test_export_orders_compete_and_return_unused_bids(self):
        rule = self.terms["policy"]["service_push"]
        asks = dict.fromkeys([TRAVEL, *CHANNELS], 0)
        paid = asks.copy()
        self.assertEqual(allocate(rule, asks, paid, 10), 10)
        asks[TRAVEL] = 0.1
        asks["Clothing & footwear"] = 5
        left = allocate(rule, asks, paid, 10)
        self.assertAlmostEqual(paid[TRAVEL], 0.1)
        self.assertAlmostEqual(paid["Clothing & footwear"], 2.8)
        self.assertAlmostEqual(fsum(paid.values()) + left, 10)
        for y in self.years:
            self.assertAlmostEqual(fsum(r["investment_bn"] for r in self.markets[y["year"]]),
                                   y["export_capital_bn"])
        for product in [TRAVEL, *CHANNELS]:
            self.assertGreater(fsum(v["sold_bn"] for v in self.run_data["trade"]
                                     if v["product"] == product), 0)

    def test_bills_reconcile_after_domestic_substitution(self):
        _, lines, _ = build(self.run_data, policy=self.terms["policy"],
                            transfer=investment_schedule()["launch_transfer"])
        accounts = by_year(export_register(self.run_data, lines))
        for y in self.years:
            travel = [r for r in accounts[y["year"]] if r["product"] == TRAVEL]
            self.assertAlmostEqual(fsum(r["investment_iqd_bn"] / RATE
                                        + r["investment_fx_usd_m"] / 1000 for r in travel),
                                   y["travel_investment_bn"])
            for r in accounts[y["year"]]:
                self.assertAlmostEqual(r["sales_usd_m"] - r["total_input_fx_usd_m"]
                                       - r["selling_fx_usd_m"], r["retained_fx_usd_m"])
