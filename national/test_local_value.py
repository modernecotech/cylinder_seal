"""Open bids, prepaid support and direct value follow the national invoices."""

from math import fsum
from unittest import TestCase

from iraq.audit import verify_competition
from iraq.life import attainment, gateway_terms, local_value as value, replay
from iraq.life.settlement import Policy


class BidTests(TestCase):
    def test_both_directions_of_the_time_tradeoff(self):
        self.assertEqual(value.interval(5, 4), (1.25, 2))
        self.assertEqual(value.interval(-5, -4), (0, 1.25))
        self.assertEqual(value.interval(1, 0), (0, 0))
        self.assertEqual(value.interval(0, 0), (0, 2))
        self.assertEqual(value.interval(-20, -5), (0, 2))
        self.assertEqual(value.interval(20, 5), (2, 2))

    def test_costs_coverage_and_no_second_award(self):
        def bid(price, readiness=1, **change):
            return value.bid("Precision machine tools", price, 1, dict(route=readiness, digital=readiness),
                             value.terms() | change)

        self.assertEqual(bid(1.07, 0)["extra_share"], 0)
        self.assertEqual(bid(1.07, lines=[])["extra_share"], 0)
        self.assertEqual(bid(1.07, hour_usd=0, downtime=0)["extra_share"], 0)
        self.assertEqual(bid(1.07, fee_factor=100)["extra_share"], 0)
        self.assertEqual(bid(.7)["direct_share"], 1)
        self.assertEqual(bid(.7)["extra_share"], 0)
        # A 7% invoice premium costs $7,000. The desk costs another $1,400.
        # Saving 12 days and 24 paperwork hours can make the offer competitive.
        r = bid(1.07)
        self.assertAlmostEqual(r["extra_share"], 1-8400/(2*(12*1100+24*10)))
        self.assertEqual(r["direct_share"], 0)
        self.assertAlmostEqual(r["extra_benefit_usd"], (2*(12*1100+24*10)-8400)/2)
        for line in value.TERMS:
            for price in (.7, .95, 1, 1.01, 1.1, 1.8):
                r = value.bid(line, price, 1, dict(route=1, digital=1), value.terms())
                self.assertLessEqual(r["direct_share"]+r["extra_share"], 1+1e-12)

    def test_invalid_specs(self):
        for change in (dict(lines=["unknown"]), dict(repeat="guess"), dict(contracts=1.2), dict(downtime=-1),
                       dict(fee_factor=0), dict(hour_usd=float("nan"))):
            with self.assertRaises(ValueError):
                value.validate(value.terms() | change)
        with self.assertRaises(ValueError):
            Policy(local_value=value.terms())
        for bids in ([10]*287, [10]*287+[-1]):
            p = gateway_terms()["policy"]
            p["prosperity"]["joint_bids_m"] = bids
            with self.assertRaises(ValueError):
                Policy(**p)


class NationalTest(TestCase):
    @classmethod
    def setUpClass(cls):
        t = gateway_terms()
        p = t["policy"]
        p["local_value"] = value.terms() | dict(repeat="always")
        p["attainment"] = attainment.terms() | dict(tender=True)
        p["prosperity"]["joint_bids_m"] = list(range(288))
        cls.policy = Policy(**p)
        r = replay(**t)
        cls.years = r["national"][1:]
        cls.rows = r["programme_domestic_bids"]
        cls.months = r["programme_monthly"]
        cls.shops = r["programme_machine_tools"]

    def test_prepaid_once_and_only_against_operating_lines(self):
        self.assertEqual((len(self.months), len(self.rows)), (288, 360))
        self.assertGreater(fsum(r["supported_bn"] for r in self.rows), 0)
        self.assertGreater(fsum(m["repeat_hold_m"] for m in self.months), 0)
        for i, m in enumerate(self.months):
            self.assertLessEqual(m["source_saved_m"]+m["repeat_hold_m"], m["source_spare_m"]+1e-7)
            self.assertEqual(m["joint_bid_m"], i)
            self.assertLessEqual(m["partnership_m"]-m["partnership_domestic_m"], i+1e-7)
        booked = {}
        for i, y in enumerate(self.years):
            rows = self.rows[15*i:15*i+15]
            weight = self.policy.prosperity["weights"]["technology"]
            self.assertLessEqual(y["desk_paid_bn"]+y["design_contracts_bn"],
                                 (y["partnership_local_bn"]-y["attainment_bn"])*weight+1e-7)
            self.assertAlmostEqual(y["desk_paid_bn"], fsum(r["desk_paid_bn"] for r in rows))
            for r in rows:
                self.assertAlmostEqual(r["booked_bn"], booked.get(r["line"], 0))
                self.assertLessEqual(r["supported_bn"], r["booked_bn"]+1e-7)
                self.assertLessEqual(r["filled_bn"], r["open_bn"]+1e-7)
                self.assertAlmostEqual(r["saved_fx_bn"], r["local_inputs_bn"]+r["direct_value_bn"])
                self.assertAlmostEqual(r["desk_paid_bn"], r["fee_usd"]*r["next_booked_bn"]/r["lot_usd"])
                booked[r["line"]] = r["next_booked_bn"]

    def test_audit_rejects_an_unfunded_booking_or_an_inflated_result(self):
        years = [(y, {}, {}, []) for y in self.years]

        def audit(rows):
            verify_competition(years, rows, self.months, self.policy, self.shops)

        audit(self.rows)
        for field in ("booked_bn", "desk_paid_bn", "direct_value_bn", "extra_share", "supported_bn"):
            rows = self.rows.copy()
            rows[-1] = dict(rows[-1])
            rows[-1][field] += 1000
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit(rows)
