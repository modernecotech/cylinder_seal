"""Opening work in the funded Iraq-wide housing and accommodation ledgers."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.audit import verify_housing
from iraq.life import replay
from iraq.life.catalogue import residents, settings
from iraq.life.domestic import Places
from iraq.life.housing import validate
from iraq.life.settlement import Policy
from test_accommodation import scenario
from test_housing_continuity import plan
from test_supply_response import shock


def line(**changes):
    return dict(project="Block A", units=177000, in_stock=0, available=0, first=2027, handover=2027,
                balance_usd=27500) | changes


def terms(*lines, first=True):
    return plan() | dict(pipeline=dict(projects=list(lines), finish_first=first))


class OpeningProjects(TestCase):
    def test_scopes_and_dates(self):
        for change in (dict(units=1.2), dict(in_stock=177001), dict(balance_usd=-1),
                       dict(in_stock=177000, available=1), dict(first=2026), dict(first=2028), dict(project=" ")):
            with self.assertRaises(ValueError):
                validate(terms(line(**change)))
        with self.assertRaises(ValueError):
            Places(settings(), terms(line(units=10_000_000, in_stock=10_000_000)))
        with self.assertRaises(ValueError):
            validate(terms(line(), line(project="block   A ")))
        with self.assertRaises(ValueError):
            validate(terms(line(), first="yes"))

    def test_prepaid_excludes_opening_stock_and_reduces_new_bids_once(self):
        p = settings(changes=dict(recover=0, retire=0))
        old = Places(p, plan())
        places = Places(p, terms(line(in_stock=77000, balance_usd=0, handover=2028)))
        for _ in range(2):
            bid = places.shelter_bids(1, 1)
            self.assertEqual(bid["finishing"], 0)
            self.assertAlmostEqual(old.shelter_bids(1, 1)["homes"]-bid["homes"], 100000*p.price/1e6)
        for t, expected in ((1, 0), (2, 100000), (3, 0)):
            assets, y = places.step(t, residents(p, t), 0, 1, network={"homes": 0, "finishing": 0})
            self.assertEqual(assets["homes"]["ready"], expected)
            self.assertEqual(assets["homes"]["investment_bn"], 0)
            self.assertEqual(y["adequate_homes_stock"], old.stock + (100000 if t >= 2 else 0))

    def test_two_million_is_a_gross_count(self):
        p = settings()
        project = line(units=2_000_000, in_stock=500000, available=1_000_000)
        sites = Places(p, terms(project))
        self.assertAlmostEqual(sites.stock - Places(p).stock, 1_000_000)
        self.assertEqual(sites.pipeline.opening, 500000)
        self.assertAlmostEqual(sites.shelter_bids(1, 1)["finishing"], 13.75)
        self.assertAlmostEqual(sites.targets["repairs"], 1300000)
        self.assertEqual(sites.active["homes"], 0)

    def test_unpaid_bid_cannot_displace_prior_repair_or_duplicate_a_new_start(self):
        p = settings()
        pipeline = Places(p, terms(line(units=3_000_000), first=False))
        bid = pipeline.shelter_bids(1, 1)
        self.assertEqual(bid["repairs"], Places(p, plan()).shelter_bids(1, 1)["repairs"])
        self.assertEqual(bid["homes"], 0)

    def test_partial_funding_and_connection_delay(self):
        p = settings(changes=dict(retire=0))
        sites = Places(p, terms(line(balance_usd=10000, handover=2029)))
        for t, pay, expected_unpaid, expected_ready in ((1, .5, 127000, 0), (2, 0, 127000, 0),
                                                        (3, .25, 102000, 75000), (4, 0, 102000, 0)):
            assets, y = sites.step(t, residents(p, t), pay, 1, network={"homes": 0, "finishing": pay})
            a = assets["homes"]
            self.assertEqual(a["starts"], 0)
            self.assertAlmostEqual(a["pipeline_unfunded"], expected_unpaid)
            self.assertAlmostEqual(a["ready"], expected_ready)
            self.assertAlmostEqual(a["after_december_service"], 25000 if t == 3 else 0)
            self.assertAlmostEqual(y["programmes_bn"], pay)

    def test_stalled_project_gets_no_early_cash_or_bids(self):
        p = settings()
        sites = Places(p, terms(line(first=2029, handover=2031)))
        self.assertEqual(sites.shelter_bids(1, 1)["finishing"], 0)
        self.assertAlmostEqual(sites.shelter_bids(3, 1)["finishing"], 177000*27500/1e9)
        with self.assertRaises(ValueError):
            sites.pipeline.award(sites, 1, 1)


def run(first, project=None):
    t = shock(flexible_power=.75, forward_tools=True, housing_plan=terms(project or line(), first=first),
              interim_housing=scenario(mutual=True))
    t["policy"]["continuity_rule"] = "construction"
    t["policy"]["housing_plan"]["offer"]["annual_saving"] = 0
    t["policy"]["industry"]["line_bn"] = 204.78267777926519
    p = settings("medium", changes=t["changes"])
    p.projection = t["population"]
    r = replay(**t)
    years = [(y, {a["id"]: a for a in r["construction"] if a["year"] == y["year"]})
             for y in r["national"]]
    return years, r["programme_monthly"], Policy(**t["policy"]), p


class NationalCompletionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.years, cls.months, cls.policy, cls.p = run(True)

    def test_finished_units_affect_january_without_a_second_invoice(self):
        years, months, _, _ = run(True, line(units=2_000_000, in_stock=500000, available=1500000))
        self.assertEqual(months[0]["interim_gap"], 800000)
        self.assertAlmostEqual(years[0][0]["adequate_homes_stock"]-self.years[0][0]["adequate_homes_stock"],
                               1500000)
        self.assertEqual(sum(y["finishing_bn"] for y, _ in years[1:]), 0)
        self.assertEqual(sum(a["homes"]["pipeline_ready"] for _, a in years[1:]), 0)

    def test_payment_does_not_backdate_a_december_move(self):
        y, assets = self.years[1]
        inherited = assets["homes"]["pipeline_ready"]
        self.assertGreater(inherited, 0)
        self.assertLess(inherited, 177000)
        self.assertEqual(assets["homes"]["starts"], 0)
        self.assertEqual(self.months[11]["interim_gap"], round(y["remaining_gap"]+inherited))
        self.assertEqual(self.months[12]["interim_gap"], round(y["remaining_gap"]))
        self.assertAlmostEqual(fsum(a["homes"]["pipeline_ready"] for _, a in self.years[1:]), 177000)
        self.assertAlmostEqual(fsum(y["finishing_bn"] for y, _ in self.years[1:]), 177000*27500/1e9)
        self.assertAlmostEqual(y["finishing_local_iqd_bn"]/1300+y["finishing_fx_bn"], y["finishing_bn"])
        self.assertAlmostEqual(y["finishing_bn"], y["housing_paid_bn"])

    def test_repair_first_cannot_spend_the_same_crew_budget_twice(self):
        years, months, _, _ = run(False)
        self.assertEqual(len(months), 288)
        self.assertEqual(years[1][0]["finishing_bn"], 0)
        self.assertGreater(years[1][1]["repairs"]["starts"], 0)
        self.assertGreater(years[1][0]["remaining_gap"], self.years[1][0]["remaining_gap"])
        self.assertLess(years[2][0]["remaining_gap"], self.years[2][0]["remaining_gap"])

    def test_no_repeated_payment_or_delivery(self):
        for key in ("pipeline_ready", "pipeline_unfunded", "pipeline_waiting", "after_december_service",
                    "finishing_bn", "finishing_fx_bn", "finishing_local_iqd_bn", "finishing_bid_bn"):
            altered = deepcopy(self.years)
            row = altered[1][0] if key.endswith("_bn") else altered[1][1]["homes"]
            row[key] += 1
            with self.assertRaises(ValueError):
                verify_housing(altered, self.months, self.policy, self.p, 1300)
