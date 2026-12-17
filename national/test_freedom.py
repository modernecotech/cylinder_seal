"""Whole-country contracts for the hours choice, common receipt and capacity register."""

from collections import Counter
from math import fsum
from unittest import TestCase

from iraq.audit import verify_staffing
from iraq.life import gateway_terms, replay
from iraq.life.freedom import account, capabilities
from iraq.life.handover_report import national_rows
from iraq.life.settlement import Policy


class Freedom(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = gateway_terms()
        policy = cls.terms["policy"]
        policy.update(take_up=4 / 5)
        policy["gateway"].update(flexible_hours=True)
        cls.run_data = replay(**cls.terms)
        cls.years = cls.run_data["national"]
        cls.months = cls.run_data["programme_monthly"]
        cls.periods = list(national_rows(cls.run_data))

    def test_hours_follow_preceding_need(self):
        self.assertEqual(len(self.periods), 288)
        changes = []
        for i, y in enumerate(self.years[1:]):
            prior = self.years[i]
            offer = prior.get("private_offered_h")
            unneeded = max(0, offer - prior["private_needed_h"]) if offer else 0
            expected = min(unneeded / offer, 0.2) if offer else 0
            actual = 1 - y["private_available_h"] / y["private_offered_h"]
            self.assertAlmostEqual(expected, actual)
            changes.append(actual)
            self.assertLessEqual(y["private_assigned_h"], y["private_available_h"] + 1e-5)
        self.assertEqual(changes[0], 0)
        self.assertAlmostEqual(changes[-1], 0.2)
        self.assertTrue(any(a > b for a, b in zip(changes, changes[1:])))
        self.assertTrue(all(p["minimum_without_pay"] for p in self.periods))

    def test_false_hour_records_fail_audit(self):
        y = self.years[-1]
        for key in ("private_offered_h", "private_available_h"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_staffing(
                    y | {key: y[key] + 1e6}, self.months[-12:], self.years[-2], self.terms["policy"]
                )

    def test_receipt_follows_cash_and_does_not_price_time(self):
        carried = 0
        for i, y in enumerate(self.years[1:]):
            window = slice(i * 12, (i + 1) * 12)
            receipt = account(y, self.periods[window], self.months[window])
            self.assertAlmostEqual(receipt["opening_dividend_bn"], carried)
            carried = receipt["closing_dividend_bn"]
            self.assertAlmostEqual(
                receipt["paid_dividend_bn"] + carried,
                receipt["reserved_dividend_bn"] + receipt["opening_dividend_bn"],
            )
            self.assertAlmostEqual(
                receipt["paid_h_per_resident"],
                fsum(p["paid_h"] for p in self.periods[window]) / (y["residents_m"] * 1e6),
            )
            self.assertAlmostEqual(
                receipt["offered_private_mh"],
                sum(receipt[k + "_private_mh"] for k in ("assigned", "declined", "unused")),
            )
            for side, full in (("fx_m", "public_fx_bn"), ("iqd_bn", "public_local_iqd_tn")):
                self.assertAlmostEqual(
                    receipt[full] * 1000,
                    fsum(
                        receipt[p + "_" + side]
                        for p in ("science", "technology", "culture", "environment")
                    ),
                )
        self.assertGreater(carried, 0)

    def test_receipt_rejects_missing_month_or_reused_cash(self):
        months = self.months[-12:]
        for rows in (
            months[:-1],
            [months[0]] * 12,
            [months[0] | {"dividend_reserved_m": months[0]["dividend_reserved_m"] + 1}] + months[1:],
        ):
            with self.assertRaises(ValueError):
                account(self.years[-1], self.periods[-12:], rows)

    def test_unbooked_capacity_respects_prior_orders_and_shared_networks(self):
        lines = self.run_data["programme_gateway_lines"]
        works = self.run_data["programme_gateway_works"]
        records = capabilities(lines, works)
        self.assertEqual(len(records), 60 * 24)
        booked = Counter()
        for line, r in zip(lines, records, strict=True):
            self.assertGreaterEqual(r["shared_room_bn"], 0)
            self.assertLessEqual(r["shared_room_bn"] + r["requested_bn"], r["installed_bn"] + 1e-7)
            if r["shared_room_bn"]:
                self.assertLessEqual(
                    (r["shared_room_bn"] + r["requested_bn"]) * line["specialists_per_bn"],
                    line["qualified"] + 1e-7,
                )
            booked[r["year"], r["network"]] += line["network_units"] + r["shared_network_units"]
            self.assertEqual(r["paid_bn"], line["receipts_bn"])
        for w in works:
            self.assertLessEqual(booked[w["year"], w["network"]], w["operating"] + 1e-5)
        self.assertTrue(any(r["shared_room_bn"] > 0 for r in records))
        with self.assertRaises(ValueError):
            capabilities(lines + lines[:1], works)

    def test_flexible_schedules_need_staffing_and_explicit_boolean(self):
        policy = gateway_terms()["policy"]
        policy["gateway"]["flexible_hours"] = 1
        with self.assertRaises(ValueError):
            Policy(**policy)
        policy["gateway"]["flexible_hours"] = True
        with self.assertRaises(ValueError):
            Policy(**(policy | dict(staffing="legacy")))
        del policy["gateway"]["flexible_hours"]
        Policy(**policy)  # earlier scenario files still work
