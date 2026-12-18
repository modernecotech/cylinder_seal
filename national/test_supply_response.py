"""Full national opening shock and accounting checks for the supply response."""

from copy import deepcopy
import json
from pathlib import Path
from math import fsum
from unittest import TestCase

from iraq.audit import verify_rescheduling
from iraq.life import replay
from iraq.life.catalogue import N
from iraq.life.delivery_evidence import terms
from iraq.life.everyday import sharing_offers
from iraq.life.gateway import SHIPMENTS_2026
from iraq.life.issuance import order_shares
from iraq.life.resilience import metered_offers, reschedule, tool_orders
from iraq.life.security import assess
from iraq.life.settlement import Policy


def shock(**options):
    t = terms()
    p = t["policy"]
    p["gateway"].update(shelter_first=True, first_oil_factor=SHIPMENTS_2026)
    p["service_plan"]["alternatives"] = sharing_offers(2)
    p.update(continuity_rule="phaseout", **options)
    return t


def invoice():
    return dict(meter="A", year=2027, month=1, offer_ref="contract", reading_ref="reading",
                consent=True, verified=True, approved_kwh=5e6, baseline_kwh=3e6,
                measured_kwh=7e6, displaced_kwh=6e6)


class SupplyRules(TestCase):
    def test_meter_readings_are_incremental_and_time_specific(self):
        self.assertEqual(sum(metered_offers([])), 0)
        for changes, expected in (({}, 4), ({"displaced_kwh": 2e6}, 2), ({"approved_kwh": 1e6}, 1),
                                  ({"measured_kwh": 2e6}, 0)):
            amounts = metered_offers([dict(invoice(), **changes)])
            self.assertEqual(amounts, (expected,) + (0,) * (12*N-1))

    def test_meter_readings_need_unique_verified_consent(self):
        for changes in ({"verified": False}, {"consent": 1}, {"measured_kwh": -1},
                        {"month": 13}, {"year": 2026}, {"reading_ref": " CONTRACT "}):
            with self.assertRaises(ValueError):
                metered_offers([dict(invoice(), **changes)])
        for changes in ({"meter": " a ", "offer_ref": "second", "reading_ref": "two"},
                        {"year": 2030, "offer_ref": "second"}):
            with self.assertRaises(ValueError):
                metered_offers([invoice(), dict(invoice(), **changes)])

    def test_invalid_policy_or_mixed_evidence(self):
        for options in (dict(flexible_power=1.01), dict(flexible_orders=(1,)),
                        dict(flexible_power=0.1, flexible_orders=metered_offers([]))):
            with self.assertRaises(ValueError):
                Policy(**shock(**options)["policy"])

    def test_essential_load_storage_and_tasks_have_priority(self):
        row = dict(charge_gwh=1, task_surplus_gwh=2, task_gwh=2, reserved_gwh=2, load_gwh=102,
                   served_gwh=82, unserved_gwh=20, essential_short_gwh=16, curtailed_gwh=9,
                   process_water_ratio=1)
        for window, free, expected in ((3, 9, 0), (5, 9, 2), (15, 9, 4), (15, 1, 1)):
            m = row.copy()
            self.assertAlmostEqual(reschedule(m, window, 1, free, 100, .8), expected)
            self.assertEqual(m["curtailed_gwh"], 9-expected)
            self.assertEqual(m["unserved_gwh"], 20-expected)
        self.assertEqual(reschedule(dict(row, process_water_ratio=.7), 7, 1, 4, 100, .8), 0)

    def test_no_unpaid_tools_or_capacity_out_of_nothing(self):
        mix = order_shares(1)
        month = dict(guarantee_due_m=95, basket_pool_m=100, basket_ready=1, retail_price=1)
        a, b = tool_orders(1, mix, 100, .001, [month])
        self.assertAlmostEqual(fsum(a), .001)
        self.assertAlmostEqual(fsum(a), fsum(b))
        self.assertTrue(all(not (x and y) for x, y in zip(a, b, strict=True)))
        for year, paid in ((1, 0), (N, 1)):
            self.assertEqual(fsum(tool_orders(year, mix, 100, paid, [month])[0]), 0)


class SupplyResponse(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = replay(**shock())
        cls.result = replay(**shock(flexible_power=.10, forward_tools=True))

    @classmethod
    def tearDownClass(cls):
        del cls.base, cls.result

    def test_whole_country_same_basic_schedule(self):
        old, new = assess(self.base), assess(self.result)
        self.assertEqual((old["short_months"], new["short_months"]), (74, 0))
        self.assertTrue(new["timing_test_passed"])
        self.assertFalse(new["universal_access_verified"])
        self.assertGreater(new["months_short_essential_power"], 0)
        self.assertEqual(len(self.result["programme_monthly"]), 288)
        self.assertEqual(self.base["programme_monthly"][0]["guarantee_due_m"],
                         self.result["programme_monthly"][0]["guarantee_due_m"])
        for a, b in zip(self.base["uses"], self.result["uses"], strict=True):
            self.assertEqual(a.get("basic_share"), b.get("basic_share"))
        self.assertFalse(any(y["receipts_bn"] or y["grid_online_mw"]
                             for y in self.result["programme_evidence_years"]))

    def test_invoice_and_dispatch_faults_fail_audit(self):
        months = self.result["programme_monthly"]
        self.assertAlmostEqual(fsum(m["shift_invoice_m"] for m in months), 330)
        technology = json.loads((Path(__file__).parent / "inputs/technology.json").read_bytes())
        verify_rescheduling(self.result["national"][1], months[:12], .1, technology)
        for key in ("shift_invoice_m", "curtailed_gwh", "shifted_gwh", "shifted_capacity_m",
                    "flexible_free_gwh", "unserved_gwh"):
            rows = deepcopy(months[:12])
            rows[0][key] += .5
            with self.assertRaises(ValueError):
                verify_rescheduling(self.result["national"][1], rows, .1, technology)

    def test_retooling_is_paid_and_lagged(self):
        uses = [u for u in self.result["uses"] if u["payer"] == "household" and u["year"] > 2026]
        self.assertGreater(fsum(u["forward_tools_bn"] for u in uses), 0)
        for y in self.result["national"][1:]:
            now = [u for u in uses if u["year"] == y["year"]]
            future = [u for u in uses if u["year"] == y["year"]+1]
            self.assertAlmostEqual(y["forward_tools_bn"], fsum(u["released_capacity_bn"] for u in now))
            budget = y["tooling_bn"] - y["plant_paid_bn"] - y.get("dedicated_bn", 0)
            self.assertLessEqual(fsum(u["targeted_tooling_bn"] for u in now), budget + 1e-8)
            if future:
                for a, b in zip(now, future, strict=True):
                    self.assertEqual(a["next_supply_share"], b["supply_share"])

    def test_private_observations_cannot_repeat_across_months(self):
        bids = metered_offers([invoice()])
        r = replay(**shock(flexible_orders=bids))
        self.assertEqual(tuple(m["shifted_gwh"] for m in r["programme_monthly"]), bids)
        self.assertNotIn("meter", r["programme_monthly"][0])
