"""Paid national housing starts, delivery dates, stock and funding checks."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.audit import verify_housing
from iraq.life import replay
from iraq.life.catalogue import OPEN, residents, settings
from iraq.life.domestic import Places
from iraq.life.fx_continuity import construction_review
from iraq.life.housing import STANDARD, validate
from iraq.life.settlement import Policy
from test_supply_response import shock


def plan():
    return dict(ahead=2, recovery=1.35/2.3,
                offer=dict(first=2030, unit_usd=30000, years=1, annual_saving=.03))


class Bids(TestCase):
    def test_invalid_bids_or_missing_construction_accounts(self):
        for change in ({"ahead": -1}, {"recovery": 1.01}, {"ahead": .5}, {"extra": True}):
            with self.assertRaises(ValueError):
                validate(plan() | change)
        for change in ({"years": 0}, {"first": 2026}, {"annual_saving": 1}, {"unit_usd": 0}):
            bid = plan()
            bid["offer"].update(change)
            with self.assertRaises(ValueError):
                validate(bid)
        with self.assertRaises(ValueError):
            Policy(housing_plan=plan())

    def test_forward_bid_counts_future_households_only_once(self):
        p = settings(changes=dict(recover=0, retire=0))
        places = Places(p, plan() | dict(recovery=0))
        places.queue["homes", 3] = 500_000
        places.queue["repairs", 2] = 100_000
        order = places.shelter_bids(1, 1)["homes"]*1e9 / places.price(STANDARD["homes"], 1)
        self.assertAlmostEqual(order, residents(p, 5)["households_m"]*1e6-places.stock-600_000)
        self.assertEqual(places.stock, Places(p).stock)
        places.queue["homes", 3] += order
        self.assertAlmostEqual(places.shelter_bids(1, 1)["homes"], 0)

    def test_only_retired_stock_enters_extra_repair_pool(self):
        p = settings(changes=dict(recover=0, retire=1))
        places = Places(p, plan() | dict(recovery=.5))
        before = places.stock
        bids = places.shelter_bids(1, 1)
        self.assertEqual(bids, places.shelter_bids(1, 1))
        self.assertEqual(places.targets["repairs"], 0)
        paid = bids | dict(homes=0)
        items, y = places.step(1, residents(p, 1), paid["repairs"], 1, network=paid)
        self.assertAlmostEqual(items["repairs"]["starts"], before*.005)
        self.assertEqual(items["repairs"]["ready"], 0)
        self.assertAlmostEqual(y["adequate_homes_stock"], before*.99)
        items, y = places.step(2, residents(p, 2), 0, 1, network={"homes": 0, "repairs": 0})
        self.assertAlmostEqual(items["repairs"]["ready"], before*.005)
        self.assertAlmostEqual(y["adequate_homes_stock"], before*.99**2+before*.005)
        self.assertAlmostEqual(places.targets["repairs"]-places.started["repairs"], before*.99*.005)

    def test_current_quote_cannot_accelerate_a_previous_order(self):
        p = settings()
        local = Places(p, plan())
        reference = Places(p)
        self.assertEqual(local.lead(STANDARD["homes"], 3), 2)
        self.assertEqual(local.lead(STANDARD["homes"], 4), 1)
        self.assertEqual(reference.lead(STANDARD["homes"], 4), 2)
        self.assertEqual(local.price(STANDARD["homes"], 4), 30000)
        self.assertEqual(local.price(STANDARD["homes"], 5), 29100)
        self.assertEqual(local.lead(STANDARD["repairs"], 3), 1)

    def test_reserve_uses_closed_bills_and_build_lag(self):
        old = dict(use_imports_bn=15, essential_gap_bn=3)
        self.assertEqual(construction_review(1, {}, 0, 0), 0)
        self.assertEqual(construction_review(2, old, 0, 0), 18)
        self.assertEqual(construction_review(3, old, 6, 0), 12)
        self.assertEqual(construction_review(3, old, 6, 1), 10)


class HousingLedger(TestCase):
    @classmethod
    def setUpClass(cls):
        t = shock(flexible_power=.75, forward_tools=True, housing_plan=plan())
        t["policy"]["continuity_rule"] = "construction"
        cls.policy = Policy(**t["policy"])
        cls.p = settings("medium", changes=t["changes"])
        cls.p.projection = t["population"]
        r = replay(**t)
        cls.months = r["programme_monthly"]
        cls.years = [(y, {a["id"]: a for a in r["construction"] if a["year"] == y["year"]})
                     for y in r["national"]]

    @classmethod
    def tearDownClass(cls):
        del cls.years, cls.months

    def test_two_paid_vintages_complete_together(self):
        self.assertEqual(len(self.months), 288)
        self.assertEqual(self.years[0][0]["year"], OPEN.year)
        self.assertGreater(self.years[1][0]["remaining_gap"], 0)
        self.assertGreater(self.years[3][1]["homes"]["starts"], 0)
        self.assertGreater(self.years[4][1]["homes"]["starts"], 0)
        self.assertAlmostEqual(self.years[5][1]["homes"]["ready"],
                               fsum(self.years[i][1]["homes"]["starts"] for i in (3, 4)))
        self.assertTrue(all(m["guarantee_gap_m"] < 1e-6 for m in self.months))
        self.assertTrue(all(y["remaining_gap"] < 1e-6 for y, _ in self.years[7:]))

    def test_reject_reused_funding_early_completion_and_wrong_stock(self):
        def verify(years):
            verify_housing(years, self.months, self.policy, self.p, 1300)
        verify(self.years)
        for key in ("housing_paid_bn", "housing_fx_bn", "housing_local_iqd_bn", "retired_homes",
                    "order_estimate_bn", "adequate_homes_stock"):
            copy = deepcopy(self.years)
            copy[4][0][key] += 1
            with self.assertRaises(ValueError):
                verify(copy)
        for key in ("ready", "starts", "investment_bn", "price_usd", "due_year"):
            copy = deepcopy(self.years)
            copy[3][1]["homes"][key] += 1
            with self.assertRaises(ValueError):
                verify(copy)
