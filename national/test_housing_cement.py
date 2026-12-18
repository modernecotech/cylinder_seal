"""Reserve domestic material once and reconcile any build-out in national accounts."""

from copy import deepcopy
from unittest import TestCase

from iraq.audit import verify_housing
from iraq.life import replay
from iraq.life.catalogue import settings
from iraq.life.domestic import Places
from iraq.life.housing import validate
from iraq.life.housing_cement import PLANT, PRICE
from iraq.life.settlement import Policy
from test_accommodation import scenario
from test_housing_pipeline import line, terms
from test_supply_response import shock


def plan(*lines, **changes):
    rule = dict(net_mt=10, homes_t=40, finishing_t=10, repairs_t=4, supply="utilities", expand=True)
    return terms(*lines) | dict(cement=rule | changes)


def award(sites, year, uptime=1, **bids):
    y = dict(year=year, utilisation_limit=uptime)
    sites.cement.reserve(sites, y, bids)
    return y, bids


class MaterialOrders(TestCase):
    def test_invalid_offers(self):
        for changes in (dict(net_mt=-1), dict(homes_t=float("nan")), dict(finishing_t=-1),
                        dict(repairs_t=True), dict(expand=1), dict(supply="unknown")):
            with self.assertRaises(ValueError):
                validate(plan(**changes))

    def test_projects_priced_in_order_and_existing_stock_excluded(self):
        a = line(project="A", units=200000, in_stock=40000, available=60000, balance_usd=10000)
        b = line(project="B", units=100000, balance_usd=20000)
        c = line(project="C", balance_usd=0)
        sites = Places(settings(), plan(b, c, a, net_mt=1.5, expand=False))
        y, paid = award(sites, 2027, finishing=3, repairs=.5, homes=1)
        self.assertAlmostEqual(paid["finishing"], 2)
        self.assertEqual(y["cement_finishing_request_t"], 2e6)
        self.assertEqual(y["cement_finishing_t"], 1.5e6)
        self.assertEqual(paid["repairs"] + paid["homes"] + paid["cement_works"], 0)
        self.assertAlmostEqual(y["cement_displaced_bn"], 2.5)

    def test_priority_and_work_without_cement(self):
        sites = Places(settings(), plan(line(), net_mt=.4, expand=False, homes_t=0))
        y, paid = award(sites, 2027, repairs=1.7, finishing=1, homes=1)
        self.assertAlmostEqual(y["cement_repairs_t"], 400000)
        self.assertEqual(paid["finishing"], 0)
        self.assertEqual(paid["homes"], 1)
        self.assertEqual(y["cement_homes_t"], 0)

    def test_outages_alone_do_not_trigger_expansion(self):
        for basis, used in (("utilities", 5e6), ("delivered", 1e7)):
            sites = Places(settings(), plan(line(units=1_000_000), supply=basis))
            y, paid = award(sites, 2027, .5, finishing=27.5)
            self.assertEqual(y["cement_used_t"], used)
            self.assertEqual(paid["cement_works"], 0)

    def test_capacity_is_paid_then_commissioned_once_and_retires(self):
        sites = Places(settings(), plan(line(units=1_000_000), net_mt=0))
        y, paid = award(sites, 2027, finishing=27.5)
        self.assertEqual(paid["finishing"], 0)
        self.assertAlmostEqual(paid["cement_works"], PRICE*1e7/1e9)
        year = 2027 + PLANT["lead"]
        for i in range(2028, year):
            y, paid = award(sites, i, finishing=27.5)
            self.assertAlmostEqual(y["cement_pending_t"], 1e7)
            self.assertAlmostEqual(paid["cement_works"] + paid["finishing"], 0)
        y, paid = award(sites, year, finishing=27.5)
        self.assertAlmostEqual(y["cement_new_t"], 1e7)
        self.assertAlmostEqual(paid["finishing"], 27.5)
        y, paid = award(sites, year+PLANT["life"], finishing=1)
        self.assertEqual(y["cement_live_t"], 0)
        self.assertEqual(paid["cement_works"] + paid["finishing"], 0)

    def test_expansion_cannot_spend_more_than_the_released_budget(self):
        sites = Places(settings(), plan(line(balance_usd=100), net_mt=0))
        y, paid = award(sites, 2027, finishing=.01)
        self.assertEqual(paid["cement_works"], .01)
        self.assertLess(y["cement_added_t"], y["cement_demand_t"])


def country():
    t = shock(flexible_power=.75, forward_tools=True, interim_housing=scenario(mutual=True),
              housing_plan=plan(line(units=2_000_000, available=1_000_000)))
    t["policy"]["continuity_rule"] = "construction"
    t["policy"]["housing_plan"]["offer"]["annual_saving"] = 0
    t["policy"]["industry"]["line_bn"] = 204.78267777926519
    return t


class NationalMaterials(TestCase):
    def test_double_booking_import_replacement_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "generic imports"):
            replay(**country())

    def test_full_national_funding_and_audit(self):
        t = country()
        t["plants"] = [p for p in t["plants"] if p["resource"] != "Cement"]
        r = replay(**t)
        p = settings("medium", changes=t["changes"])
        p.projection = t["population"]
        years = [(y, {a["id"]: a for a in r["construction"] if a["year"] == y["year"]})
                 for y in r["national"]]
        self.assertEqual(len(r["programme_monthly"]), 288)
        self.assertGreater(years[4][0]["cement_gap_t"], 0)
        self.assertGreater(years[7][0]["cement_new_t"], 0)
        for y, assets in years[1:]:
            self.assertAlmostEqual(y["cement_capital_local_iqd_bn"]/1300 + y["cement_capital_fx_bn"],
                                   assets["cement_works"]["investment_bn"])
            self.assertAlmostEqual(y["cement_existing_t"]+y["cement_new_t"], y["cement_used_t"])
        for k in ("used_t", "live_t", "new_t", "finishing_t", "homes_request_t", "added_t",
                  "capital_local_iqd_bn", "capital_fx_bn", "parts_fx_bn", "running_local_iqd_bn"):
            altered = deepcopy(years)
            altered[4][0]["cement_"+k] += 1
            with self.assertRaises(ValueError):
                verify_housing(altered, r["programme_monthly"], Policy(**t["policy"]), p, 1300)
