"""Freight orders, estate claims and the full Iraqi settlement."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.life import gateway_terms, replay, desert
from iraq.life.crossroads import Freight, LINE, terms, validate
from iraq.life.freedom import capabilities
from iraq.life.settlement import Policy


class FreightTest(TestCase):
    def test_buyer_book_survives_renaming_a_route(self):
        p = terms()
        p["lanes"].append(p["lanes"][0] | dict(via="Second border label"))
        with self.assertRaises(ValueError):
            validate(p)

    def test_no_mixed_order_sources(self):
        p = gateway_terms()["policy"]
        for change in (dict(documented_orders=[]), dict(gateway=None)):
            with self.assertRaises(ValueError):
                Policy(**(p | change), freight=terms())
        p["international"]["buyers"][0]["product"] = LINE
        with self.assertRaises(ValueError):
            Policy(**p, freight=terms())

    def test_invalid_bids(self):
        for edit in (dict(fee=0), dict(on_time=1.01), dict(late_hours=-1),
                     dict(road_slots=-1), dict(existing_operators=1.2)):
            with self.assertRaises(ValueError):
                validate(terms() | edit)

    def test_price_time_and_rail_access(self):
        fast = Freight(terms())
        slow = Freight(terms() | dict(border_hours=48))
        costly = Freight(terms() | dict(fee=10000))
        self.assertEqual(sum(q["fresh"] for q in costly.offers(2050)), 0)
        self.assertLess(sum(q["fresh"] for q in slow.offers(2050)), sum(q["fresh"] for q in fast.offers(2050)))
        self.assertTrue(all(not q["pool"] for q in fast.offers(2050) if q["mode"] == "rail"))
        fast.rail = True
        self.assertTrue(all(q["pool"] for q in fast.offers(2050) if q["mode"] == "rail"))

    def test_only_collected_loads_renew(self):
        book = Freight(terms())
        unit = book.rule["fee"]/1e9
        book.close(2027, dict(delivered_bn=100*unit, sold_bn=40*unit, inputs_bn=20*unit, repeat_bn=0))
        self.assertAlmostEqual(fsum(q["returning"] for q in book.offers(2028)), 40*book.rule["on_time"])
        self.assertAlmostEqual(fsum(q["handled_t"] for q in book.rows), 100*18)
        with self.assertRaises(ValueError):
            book.close(2028, dict(delivered_bn=0, sold_bn=1, inputs_bn=0, repeat_bn=0))

    def test_fixed_slots_do_not_expand_with_price(self):
        for fee in (950, 1250, 1875):
            book = Freight(terms() | dict(fee=fee))
            spec = book.product({})
            self.assertAlmostEqual(spec["capital"] * fee, book.rule["capital_per_annual_load"])
            self.assertAlmostEqual(book.road_need(140000*fee/1e9)*1e9/fee, 20000)


class NationalTest(TestCase):
    @classmethod
    def setUpClass(cls):
        t = gateway_terms()
        t["policy"]["freight"] = terms()
        t["policy"]["service_push"]["match_bids"] = True
        t["policy"]["service_plan"]["alternatives"] = desert.offers()
        cls.run_data = replay(**t)
        cls.y = cls.run_data["national"][-1]
        cls.assets = {a["id"]: a for a in cls.run_data["construction"] if a["year"] == 2050}
        cls.services = {a["activity"]: a for a in cls.run_data["programme_services"] if a["year"] == 2050}

    def test_all_years_match_physical_and_cash_accounts(self):
        r = self.run_data
        self.assertEqual(len(r["programme_monthly"]), 288)
        self.assertEqual(len(r["programme_freight"]), 24*len(terms()["lanes"]))
        capabilities(r["programme_gateway_lines"], r["programme_gateway_works"])
        previous = {}
        for y in r["national"][1:]:
            rows = [q for q in r["programme_freight"] if q["year"] == y["year"]]
            flow = next(a for a in r["trade"] if a["year"] == y["year"] and a["product"] == LINE)
            self.assertAlmostEqual(fsum(q["moved"] for q in rows)*terms()["fee"]/1e9, flow["delivered_bn"])
            self.assertAlmostEqual(fsum(q["paid_loads"] for q in rows), flow["paid_units"])
            self.assertAlmostEqual(fsum(q["receipts_bn"]-q["inputs_bn"] for q in rows)
                                   - flow["fees_bn"], flow["net_bn"])
            for q in rows:
                self.assertLessEqual(q["repeat_paid"], previous.get(q["book"], 0)+1e-6)
                previous[q["book"]] = q["paid_loads"]
                if q["mode"] == "rail" and not y["rail_reopened_km"]:
                    self.assertEqual(q["moved"], 0)
        self.assertGreater(fsum(previous.values()), 0)

    def sites(self, sites, assets=None):
        return desert.allocate(sites, self.y, assets or self.assets, self.services, 1300)

    def test_consent_water_and_dry_methods(self):
        self.assertEqual(self.sites(desert.plan(consent=False)), [])
        self.assertEqual(sum(a["ha"] for a in self.sites(desert.plan(water=0))), 0)
        dry = self.sites(desert.plan(water=0, dry=True))
        self.assertGreater(fsum(a["ha"] for a in dry), 0)
        self.assertFalse(any(a["ha"] and a["use"] not in ("ecology", "solar") for a in dry))
        self.assertEqual(fsum(a["reuse_m3"] for a in dry), 0)

    def test_no_multiplication_of_buildings_or_contracts(self):
        assets = deepcopy(self.assets)
        assets["factories"]["operational"] = 1000
        plots = self.sites(desert.plan(), assets)
        self.assertLessEqual(fsum(a["asset_units"] for a in plots if a["asset"] == "factories"), 1000.0001)
        p = deepcopy(desert.plan())
        p["uses"][1]["activity"] = p["uses"][0]["activity"]
        with self.assertRaises(ValueError):
            self.sites(p)
        p = deepcopy(desert.plan())
        p["sites"].append(p["sites"][0])
        with self.assertRaises(ValueError):
            self.sites(p)

    def test_maximising_coverage_can_reduce_cultivation(self):
        most = self.sites(desert.plan(water=.5, priority="area"))
        farms = self.sites(desert.plan(water=.5, priority="growing"))
        self.assertAlmostEqual(fsum(r["reuse_m3"] for r in most), fsum(r["reuse_m3"] for r in farms))
        self.assertGreater(fsum(r["ha"] for r in most), fsum(r["ha"] for r in farms))
        self.assertLess(fsum(r["ha"] for r in most if r["use"] == "growing"),
                        fsum(r["ha"] for r in farms if r["use"] == "growing"))

    def test_annual_land_and_treatment_must_be_operating(self):
        assets = deepcopy(self.assets)
        assets["sanitation"]["operating_screen_bn"] = 0
        self.assertEqual(sum(a["ha"] for a in self.sites(desert.plan(), assets)), 0)
        with self.assertRaises(ValueError):
            self.sites(desert.plan(scale=-1))
