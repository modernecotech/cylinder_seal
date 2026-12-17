"""Private record contracts. These fixtures never enter the published national paths."""

from copy import deepcopy
from math import fsum
import unittest

from iraq.life import machine_terms, replay
from iraq.life.fieldwork import books
from iraq.life.settlement import Policy
from iraq.life.trade import register
from iraq.life.trials import TrialBook, verify
from test_calibration import pilot


def lot(line="administration", unit="application checked", year=2032):
    return dict(
        line=line,
        unit=unit,
        facility=line + " facility",
        supplier="supplier",
        buyer="buyer",
        test_ref=line + " inspection",
        trial_ref=line + " receipt",
        repeat_ref=line + " repeat",
        capacity_ref=line + " reservation",
        trial_year=2028,
        repeat_year=2029,
        review_year=2030,
        order_year=year,
        accepted=True,
        repair_passed=True,
        tested_units=100,
        accepted_units=80,
        hours=10,
        operator_hours=5,
        kwh=5,
        water_m3=2,
        imports_usd=200,
        local_cost_usd=450,
        warranty_usd=50,
        collected_usd=1000,
        repeat_units=40,
        repeat_usd=400,
        reserved_units=8000000,
        reserved_hours=1000000,
        reserved_kwh=500000,
        reserved_water_m3=200000,
        reserved_imports_usd=20000000,
    )


def path():
    return dict(
        programme="F",
        buyer="B",
        **{
            k: dict(reference="event " + k, year=2023 + j)
            for j, k in enumerate(("reached", "aware", "trusted", "qualified"))
        },
    )


class Trials(unittest.TestCase):
    def test_blank_or_omitted_is_explicit(self):
        for rule in ({}, {"all": []}, {"ai": None}, {"machines": [lot()]}, {"robotics": [lot()]}):
            with self.assertRaises(ValueError):
                TrialBook(rule)
        with self.assertRaises(ValueError):
            Policy(production_trials={"machines": []})
        self.assertEqual(TrialBook({"ai": []}).offer("administration", 2031), (0, 0))

    def test_measurement_reservations_and_warranty(self):
        book = TrialBook({"ai": [lot()]})
        costly = TrialBook({"ai": [lot() | dict(warranty_usd=400)]}).rows[0]
        self.assertEqual(costly["trial_margin_usd"], -50)
        self.assertEqual(costly["accepted_share"], 0.8)
        self.assertEqual(costly["foreign_inputs_per_accepted_usd"], 2.5)
        self.assertGreater(costly["capacity"], 0)
        self.assertEqual(book.offer("administration", 2031), (0, 0))
        self.assertEqual(book.offer("administration", 2032), (2e6, 0.6))
        self.assertEqual(book.offer("administration", 2033), (0, 0))
        for key in ("hours", "kwh", "water_m3", "imports_usd", "units"):
            name = "reserved_" + key
            book = TrialBook({"ai": [lot() | {name: lot()[name] / 2}]})
            self.assertEqual(book.offer("administration", 2032), (1e6, 0.6))
        for change in (
            dict(accepted=False),
            dict(collected_usd=0),
            dict(repeat_usd=0),
            dict(repair_passed=False),
            dict(operator_hours=20),
        ):
            self.assertFalse(TrialBook({"ai": [lot() | change]}).rows[0]["capacity"])
        for change in (
            dict(water_m3=-1),
            dict(repeat_year=2027),
            dict(kwh=float("nan")),
            dict(order_year=2030),
            dict(unit="dollars"),
            dict(accepted_units=101),
            dict(accepted=1),
            dict(capacity_ref=lot()["trial_ref"].upper()),
        ):
            with self.assertRaises(ValueError):
                TrialBook({"ai": [lot() | change]})

    def test_no_duplicate_capacity_or_receipts_across_books(self):
        a = lot()
        b = lot("accounting", "invoice reconciled")
        with self.assertRaisesRegex(ValueError, "facility-year"):
            TrialBook({"ai": [a, b | dict(facility=a["facility"].upper())]})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            TrialBook({"ai": [a, b | dict(repeat_ref=a["trial_ref"])]})
        for change in (dict(trial_ref="R2"), dict(order_year=2045, facility="Packaging Line 1")):
            with self.assertRaises(ValueError):
                books([pilot()], register([]), 1300, trials=TrialBook({"ai": [a | change]}))

    def test_channel_needs_a_dated_path_to_a_paying_buyer(self):
        project = pilot()

        def result():
            contracts, (summary,) = books([project], register([]), 1300)
            return contracts, summary

        initial, report = result()
        self.assertEqual(report["traced_incremental_usd"], 0)
        offer = project["offers"][0]
        offer["lead"] = path()
        traced, report = result()
        self.assertEqual(report["traced_incremental_usd"], 550)
        self.assertEqual(report["traced_buyers"], 1)
        self.assertEqual(next(iter(traced.values()))[0][4]["source_channel"], "education")
        self.assertEqual(next(iter(initial.values()))[0][-1], next(iter(traced.values()))[0][-1])
        offer["repeat"] = None
        self.assertEqual(result()[1]["traced_incremental_usd"], 0)
        for change in (
            dict(buyer="other"),
            dict(programme="other"),
            dict(trusted=dict(year=2028, reference="late")),
            dict(qualified=dict(year=2026, reference="R1")),
        ):
            offer["lead"] = path() | change
            with self.assertRaises(ValueError):
                result()

    def test_accepted_bids_flow_through_national_commissioning(self):
        terms = machine_terms()
        terms["policy"]["production_trials"] = {
            "ai": [lot()],
            "robotics": [],
            "machines": [lot("Precision machine tools", "tool", 2035)],
        }
        run = replay(**terms)
        self.assertEqual(len(run["programme_regional_provision"]), 288 * 18)
        shops = run["programme_machine_tools"]
        tasks = run["programme_automation"]
        self.assertEqual(len(run["programme_production_trials"]), 2)
        awards = [r for r in tasks if r["orders_h"]]
        self.assertEqual([(r["year"], r["task"]) for r in awards], [(2032, "administration")])
        self.assertLessEqual(awards[0]["orders_h"], 2e6)
        active = [r for r in tasks if r["saved_h"]]
        self.assertEqual(active[0]["year"], 2033)
        for r in active:
            self.assertLessEqual(r["saved_h"], r["attempt_h"] * 0.6 + 1e-6)
        self.assertAlmostEqual(fsum(r["installed_next_bn"] for r in shops), 0.08)
        self.assertGreater(fsum(r["delivered_bn"] for r in shops), 0)
        self.assertFalse(any(r["delivered_bn"] for r in shops if r["year"] <= 2035))
        policy = Policy(**terms["policy"])
        for key in ("orders_h", "saved_h"):
            bad = deepcopy(tasks)
            bad[0][key] = 1
            with self.assertRaisesRegex(ValueError, "unsupported|unproven"):
                verify(policy, shops, bad)
        shops[0]["installed_next_bn"] = 1
        with self.assertRaisesRegex(ValueError, "unsupported"):
            verify(policy, shops, tasks)
