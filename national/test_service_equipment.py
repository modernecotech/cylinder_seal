"""Service work, local manufacturing and imported inputs must settle together."""

from math import fsum
from unittest import TestCase

from engine.social import services
from iraq.audit import verify_service_tools
from iraq.life import equipped_terms, provision_terms, replay
from iraq.life.publish import TESTS, OPTIONS
from iraq.life.security import assess
from iraq.life.service_tools import ROUTINES
from iraq.life.services import contracts
from iraq.life.settlement import Policy
from iraq.life.sourcing import Sourcing


class ServiceEquipment(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = equipped_terms()
        cls.run_data = replay(**cls.terms)
        cls.base = replay(**provision_terms())
        cls.months = cls.run_data["programme_monthly"]
        cls.lines = cls.run_data["programme_services"]

    def test_reader_matches_protected_terms(self):
        self.assertEqual(self.terms["changes"], TESTS["serviceEquipment"][1])
        self.assertEqual(self.terms["policy"], OPTIONS["serviceEquipment"]["policy"])
        self.assertNotIn("routine_tools", provision_terms()["policy"])
        for invalid in (
            {"routine_tools": 1},
            {"local_service_tools": "false"},
            {"provision": ["housing"]},
        ):
            with self.assertRaisesRegex(ValueError, "service equipment"):
                Policy(**(self.terms["policy"] | invalid))

    def test_activated_machines_serve_real_work(self):
        self.assertTrue(assess(self.run_data)["timing_test_passed"])
        self.assertFalse(assess(self.run_data)["universal_access_verified"])
        self.assertEqual(len(self.lines), 94 * 24)
        for r in self.lines:
            if r["year"] == 2027:
                self.assertEqual(r["tool_bid_m"], 0)
                self.assertEqual(r["routine_h"], 0)
            if r["activity"] not in ROUTINES:
                self.assertEqual(r["routine_h"], 0)
        end = self.run_data["national"][-1]
        prior = self.base["national"][-1]
        self.assertGreater(end["service_routine_h"], 0)
        self.assertGreater(end["care_need_share"], prior["care_need_share"])
        self.assertLess(end["contract_fx_bn"], prior["contract_fx_bn"])
        self.assertGreater(end["source_service_bn"], 0)
        self.assertLess(end["source_service_bn"], end["service_tools_bn"])

    def test_routine_automation_cannot_convert_volunteers_to_machines(self):
        policy, bundle = contracts()
        meal = [(r, w) for r, w in bundle if r["id"] == "care_meals"]

        def quote(p):
            return services.operate(
                meal,
                policy | dict(local=0, payroll_only=True, care=1, care_budget=1) | p,
                dict(wet=1, cost=1),
                0.5,
                100,
                0.01,
                1,
                100,
                True,
                prepaid_staff=True,
            )["lines"][0]

        manual = quote(dict(routine_rates={}))
        assisted = quote(dict(routine_rates={"care_meals": 0.5}))
        self.assertEqual(manual, assisted)
        self.assertGreater(assisted["voluntary_h"], 0)
        plain = quote(dict(routine_rates={}, paid_cover=1))
        paid = quote(dict(routine_rates={"care_meals": 0.5}, paid_cover=1))
        self.assertEqual(paid["voluntary_h"], 0)
        self.assertAlmostEqual(plain["paid_h"] - paid["paid_h"], paid["routine_h"])
        self.assertGreater(paid["routine_h"], 0)
        self.assertAlmostEqual(paid["power_kwh"] - plain["power_kwh"], paid["routine_h"] * 0.25)
        self.assertAlmostEqual(
            paid["imports"] - plain["imports"], paid["routine_h"] * policy["equipment_cost"]
        )

    def test_one_factory_cannot_fill_both_orders_in_full(self):
        supplier = Sourcing(self.terms["policy"]["sourcing"])
        supplier.factor = 1
        supplier.inputs = dict(factory=0, business=0)

        def order(idle, capacity):
            row = {}
            supplier.clear(
                row, idle, capacity, 0, 100, 0, True, kit=0.4, unfunded=0, foreign_cash=0, service=100
            )
            return row

        for idle, capacity in ((0, 100), (100, 0)):
            self.assertEqual(order(idle, capacity)["source_delivered_m"], 0)
        for idle, capacity in ((83, 200), (200, 100)):
            row = order(idle, capacity)
            self.assertAlmostEqual(row["source_service_m"], 50)
            self.assertAlmostEqual(row["source_machines_m"], 50)
            self.assertAlmostEqual(row["source_raw_m"], 12)
            self.assertAlmostEqual(row["source_advanced_m"], 5)
            self.assertAlmostEqual(row["source_service_saving_m"], 41.5)
            self.assertAlmostEqual(row["source_saved_m"], 83)

    def test_supplier_requires_past_design_and_installation(self):
        terms = equipped_terms()
        terms["policy"]["local_technology"]["design_share"] = 0
        y = replay(**terms)["national"][-1]
        self.assertGreater(y["service_tools_bn"], 0)
        self.assertGreater(y["service_routine_h"], 0)
        self.assertEqual(y["source_service_bn"], 0)
        self.assertEqual(y["source_service_saving_bn"], 0)

    def test_fx_reserved_before_the_later_supplier_award(self):
        for m in self.months:
            saved = m["source_service_saving_m"]
            self.assertAlmostEqual(saved, m["source_service_m"] * 0.83)
            self.assertGreaterEqual(m["contract_bid_fx_m"] + 1e-6, m["contract_fx_m"] + saved)
            self.assertAlmostEqual(
                m["contract_fx_m"] + saved, m["service_tools_m"] + m["contract_material_fx_m"]
            )
            self.assertLessEqual(m["source_delivered_m"], m["source_qualified_m"] + 1e-6)
            self.assertLessEqual(m["source_saved_m"], m["source_spare_m"] + 1e-6)
            self.assertLessEqual(m["extra_care_fx_m"], m["contract_fx_m"] + 1e-6)
        self.assertAlmostEqual(
            fsum(r["imports_m"] for r in self.lines),
            fsum(m["contract_fx_m"] for m in self.months),
            places=5,
        )

    def test_shorter_shifts_are_a_separate_offer(self):
        t = equipped_terms()
        t["policy"]["local_technology"]["public_redeployment"] = 0.98
        run = replay(**t)
        self.assertTrue(assess(run)["timing_test_passed"])
        old = self.base["national"][-1]
        end = run["national"][-1]
        self.assertLess(end["paid_h_per_adult"], old["paid_h_per_adult"])
        self.assertGreater(end["care_need_share"], old["care_need_share"])

    def test_shorter_shifts_only_spend_realised_hours_once(self):
        t = equipped_terms()
        t["policy"]["routine_time_off"] = 0.5
        run = replay(**t)
        months = run["programme_monthly"]
        self.assertTrue(assess(run)["timing_test_passed"])
        self.assertEqual(months[0]["care_time_off_h"], 0)
        self.assertGreater(months[-1]["care_time_off_h"], 0)
        for m in months:
            self.assertAlmostEqual(m["care_time_off_h"], 0.5 * m["extra_care_routine_h"], places=5)
            self.assertLessEqual(m["extra_care_routine_h"], m["service_routine_h"] + 1e-6)
            self.assertLessEqual(m["care_time_off_h"] + m["reassigned_h"], m["available_service_h"] + 1e-5)
            if not m["extra_care_m"]:
                self.assertEqual(m["care_time_off_h"], 0)
        for invalid in (dict(routine_time_off=1.5), dict(routine_tools=False)):
            with self.assertRaises(ValueError):
                Policy(**(t["policy"] | invalid))

    def test_inconsistent_service_register_rejected(self):
        y = self.run_data["national"][-1]
        tasks = self.run_data["programme_automation"][-12:]
        lines = self.lines[-94:]
        for k in (
            "paid_h",
            "machine_h",
            "routine_h",
            "power_gwh",
            "tool_bid_m",
            "tool_local_m",
            "automation_m",
        ):
            damaged = [lines[0] | {k: lines[0][k] + 1e6}, *lines[1:]]
            with self.assertRaises(ValueError):
                verify_service_tools(y, self.months[-12:], tasks, damaged, self.terms["policy"])
