"""Whole-country access, replacement contracts and visitor investment."""

from math import fsum
from unittest import TestCase

from iraq.life import gateway_terms, replay
from iraq.life.everyday import (
    NEEDS, SHARING, access_bounds, national_account, select, sharing_offers, tradeoffs, validate_offers,
)
from iraq.life.handover_report import national_rows
from iraq.life.services import contracts
from iraq.life.settlement import Policy


class AccessAndOffers(TestCase):
    def test_one_resident_missing_several_essentials_counts_once(self):
        n = 50_000_000
        counts = dict.fromkeys((name for name, _, _ in NEEDS), 47_500_000)
        self.assertEqual(access_bounds(n, counts), (50, 95))
        self.assertEqual(access_bounds(n, counts, 40_000_000), (80, 80))
        for impossible in (24_999_999, 47_500_001):
            with self.assertRaises(ValueError):
                access_bounds(n, counts, impossible)
        counts["Medicine"] = None
        self.assertEqual(access_bounds(n, counts), (0, 95))
        for bad in (-1, n + 1, 0.5, True, float("nan")):
            with self.assertRaises(ValueError):
                access_bounds(n, counts | {"Housing": bad})
        with self.assertRaises(ValueError):
            access_bounds(n, {})

    def test_rebid_and_retire_without_losing_entitlement(self):
        items = contracts()[1]
        single, _ = select(items, sharing_offers(1), 2027, 1)
        self.assertEqual(list(items), single)
        bid = next(x for x in sharing_offers(2) if x["activity"] == "culture_cinema")
        key = bid["activity"]
        bid.update(first=2028, last=2029)
        validate_offers([bid], items)
        for year, accepted, price in ((2027, True, 1), (2028, False, 1),
                                      (2029, True, 0), (2030, True, 1)):
            lines, awards = select(items, [bid | dict(accepted=accepted)], year, price)
            self.assertEqual(awards[key]["method"], "Standard")
            self.assertEqual(lines, list(items))
        cheaper = bid | dict(method="Lower bid", coordination_usd=0)
        lines, awards = select(items, [bid, cheaper], 2028, 1)
        self.assertEqual((lines, awards), select(items, [cheaper, bid], 2028, 1))
        self.assertEqual(awards[key]["method"], "Lower bid")
        self.assertEqual(len(lines), len(items))
        for (new, weight), (old, original) in zip(lines, items, strict=True):
            self.assertEqual(weight, original)
            self.assertEqual(new, old | {"capital_usd": old["capital_usd"] / 2}
                             if old["id"] == key else old)

    def test_invalid_bids_and_switches(self):
        items = contracts()[1]
        bid = sharing_offers(2)[0]
        for change in (dict(turns=0), dict(coordination_usd=-1), dict(activity="absent"),
                       dict(accepted=1), dict(last=2026), dict(method="Standard")):
            with self.assertRaises(ValueError):
                validate_offers([bid | change], items)
        with self.assertRaises(ValueError):
            validate_offers([bid, bid], items)
        for section, key in (("gateway", "shelter_first"), ("service_push", "expand_routes"),
                             ("service_push", "match_bids")):
            terms = gateway_terms()["policy"]
            terms[section][key] = "yes"
            with self.assertRaises(ValueError):
                Policy(**terms)


class WholeCountry(TestCase):
    @classmethod
    def setUpClass(cls):
        terms = gateway_terms()
        policy = terms["policy"]
        policy["service_plan"]["alternatives"] = sharing_offers(2)
        policy["service_push"].update(expand_routes=True, match_bids=True)
        cls.country = replay(**terms)
        cls.months = list(national_rows(cls.country))

    def inputs(self, y):
        def rows(name):
            return [r for r in self.country[name] if r["year"] == y["year"]]

        return dict(
            y=y, period=[r for r in self.months if r["year"] == y["year"]],
            months=rows("programme_monthly"),
            uses=[r for r in rows("uses") if r["payer"] == "household"],
            services=rows("programme_services"), routes=rows("programme_visitor_routes"),
            products=rows("programme_gateway_lines"),
        )

    def test_new_sites_require_paid_rooms_and_buyers(self):
        self.assertEqual(len(self.months), 288)
        self.assertEqual(len(self.country["programme_services"]), 94 * 24)
        self.assertEqual(len(self.country["programme_visitor_routes"]), 9 * 24)
        for year in self.country["national"][1:]:
            values = self.inputs(year)
            result = national_account(**values)
            self.assertIsNone(result["life_evaluation"])
            self.assertIsNone(result["access_all_ten_pct"])
            self.assertIsNone(result["medicine_access_pct"])
            self.assertTrue(0 < result["new_methods"] <= len(SHARING))
            self.assertAlmostEqual(result["visitor_rooms"], fsum(
                r["room_starts"] for r in self.country["programme_visitor_routes"]
                if r["due_year"] <= year["year"]
            ), places=5)
            for row in values["routes"]:
                self.assertLessEqual(row["trips"], min(row["requested_trips"], row["available_trips"]) + 1e-6)
            if year["year"] < 2030:
                self.assertEqual(result["visitor_trips_m"], 0)
        self.assertGreater(result["visitor_trips_m"], 12)

    def test_tradeoffs_retain_ties_and_remove_only_dominated_paths(self):
        from iraq.life.freedom import account

        rows = []
        for year in self.country["national"][1:]:
            values = self.inputs(year)
            rows.append(dict(
                year=year["year"], provision_gaps=sum(not x["provision_met"] for x in values["period"]),
                **national_account(**values),
                **account(year, values["period"], values["months"]),
            ))

        def path(name, change=None, passed=True):
            years = [*rows[:-1], rows[-1] | (change or {})]
            return dict(case=name, finance_and_order_pass=passed), years, {}

        baseline = path("Current")
        _, kept = tradeoffs([baseline, path("Tie"), path("Shorter", {"paid_mh": 0}, False)])
        self.assertEqual(set(kept), {"Current", "Tie"})
        _, kept = tradeoffs([baseline, path("Fewer hours", {"paid_mh": 0})])
        self.assertEqual(set(kept), {"Current", "Fewer hours"})
        more_access = path("Provision", {"foundation_months": 12})
        more_access[1][0] = rows[0] | {"foundation_months": 1}
        more_tuition = path("Learning", {"tutoring_mh": rows[-1]["tutoring_mh"] + 1})
        count, kept = tradeoffs([baseline, more_access, more_tuition])
        self.assertEqual(count, 3)
        self.assertEqual(set(kept), {"Provision", "Learning"})

    def test_reject_missing_service_duplicate_route_and_unearned_sales(self):
        values = self.inputs(self.country["national"][-1])
        routes = values["routes"]
        for change in (dict(services=values["services"][1:]), dict(routes=[routes[1], *routes[1:]]),
                       dict(routes=[routes[0] | {"sales_bn": routes[0]["sales_bn"] + 1}, *routes[1:]]),
                       dict(routes=[routes[0] | {"trips": routes[0]["available_trips"] + 1}, *routes[1:]]),
                       dict(period=values["period"][1:])):
            with self.assertRaises(ValueError):
                national_account(**(values | change))

    def test_first_housing_invoice_and_no_retroactive_credit(self):
        terms = gateway_terms()
        terms["policy"]["gateway"]["shelter_first"] = True
        housing = list(national_rows(replay(**terms)))
        self.assertGreater(housing[0]["housing_gap"], 2_000_000)
        self.assertTrue(all(r["minimum_without_pay"] for r in housing))
        for path, expected in ((housing, 2035), (self.months, 2038)):
            first = next(r for r in path if r["housing_gap"] <= 1e-6)
            self.assertEqual((first["year"], first["month"]), (expected, 12))
