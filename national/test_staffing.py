"""Labour, installed capacity, unfulfilled orders and grid renewal."""

from copy import deepcopy
from unittest import TestCase

from engine.technology import tasks
from iraq.audit import verify_staffing
from iraq.life import equipped_terms, replay
from iraq.life.productivity import terms
from iraq.life.security import assess
from iraq.life.settlement import Policy


def reduced():
    case = equipped_terms()
    case["changes"]["invest"] = 40
    case["policy"].update(take_up=0.2, take_up_from=2034, import_fallback=0.5)
    case["policy"]["local_technology"]["public_redeployment"] = 0.5
    return case


class Staffing(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = reduced()
        cls.result = replay(**cls.case)
        cls.years = cls.result["national"]
        cls.constrained = next(y for y in cls.years[1:] if y["staffing_gap_bn"] > 0)

    def test_dispatch_preserves_work_and_staff(self):
        y = self.constrained
        self.assertGreater(y["private_work_share"], 0)
        self.assertLess(y["private_work_share"], 1)
        self.assertLessEqual(y["private_assigned_h"], y["private_available_h"])
        self.assertGreater(y["private_needed_h"], y["private_available_h"])
        self.assertGreater(y["task_support_h"], 0)
        self.assertGreater(y["task_unserved_h"], 0)
        self.assertLess(y["task_saved_h"], y["task_work_h"])
        trades = [r for r in self.result["trade"] if r["year"] == y["year"]]
        self.assertEqual(len(trades), 60)
        for r in trades:
            self.assertEqual(r["work_coverage"], y["private_work_share"])
        self.assertTrue(assess(self.result)["timing_test_passed"])

    def test_full_staffing_and_no_unearned_income(self):
        for i, y in enumerate(self.years[1:]):
            months = self.result["programme_monthly"][i * 12 : (i + 1) * 12]
            self.assertAlmostEqual(
                y["annual_real_gdp_bn"], sum(m["goods_and_services_va_m"] for m in months) / 1000
            )
            if y["private_work_share"] == 1:
                self.assertEqual(y["staffing_gap_bn"], 0)
                self.assertEqual(y["task_unserved_h"], 0)
        y = self.constrained
        after = self.years[y["year"] - 2026 + 1]
        self.assertGreater(
            after["task_requested_h"] * after["output_usd_h"] / 1e9, y["annual_real_gdp_bn"]
        )

    def test_no_private_hours_no_free_maintenance(self):
        case = reduced()
        case["policy"].update(take_up=0, take_up_from=2050)
        last = replay(**case)["national"][-1]
        self.assertGreater(last["installed_task_h"], 0)
        self.assertEqual(last["task_work_h"], last["task_public_h"])
        for key in (
            "private_work_share",
            "private_assigned_h",
            "task_support_h",
            "task_saved_h",
            "task_setup_h",
            "grid_started_mw",
        ):
            self.assertEqual(last[key], 0, key)

    def test_grid_projects_share_paid_crews_and_return_to_tender(self):
        years = self.years[1:]
        self.assertTrue(any(y["grid_start_offer_mw"] > y["grid_started_mw"] + 1 for y in years))
        self.assertTrue(
            any(
                y["grid_completed_mw"] > 0 and y["task_capital_bn"] > 0 and y["network_site_h"] > 0
                for y in years
            )
        )
        for y in years:
            self.assertLessEqual(y["grid_peak_stage_h"], y["grid_followup_pool_h"] + 1e-5)
            self.assertLessEqual(y["network_site_h"] + y["task_setup_h"], y["task_build_pool_h"] + 1e-5)

    def test_audit_rejects_overbooking_and_false_demand(self):
        y = self.constrained
        i = y["year"] - 2027
        months = self.result["programme_monthly"][i * 12 : (i + 1) * 12]
        for key in (
            "task_work_h",
            "private_available_h",
            "private_assigned_h",
            "task_requested_h",
            "staff_home_gap_bn",
            "staffing_gap_bn",
            "task_order_scale",
            "grid_peak_stage_h",
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_staffing(y | {key: y[key] + 100}, months, self.years[i], self.case["policy"])

    def test_legacy_control_keeps_the_disruption_visible(self):
        case = reduced()
        case["policy"]["staffing"] = "legacy"
        old = replay(**case)
        self.assertGreater(assess(old)["short_months"], assess(self.result)["short_months"])
        self.assertNotIn("staffing_gap_bn", old["national"][-1])
        with self.assertRaises(ValueError):
            Policy(**(case["policy"] | {"staffing": "unknown"}))


class EquipmentBid(TestCase):
    def test_order_volume_does_not_produce_or_save_hours_today(self):
        world = terms()[1]["defaults"] | dict(year=2027)
        capacity = dict.fromkeys(("cash_m", "fx_m", "gwh", "hours", "mm3"), 1e8)
        actual = dict.fromkeys(tasks.USES, 1000)
        profile = tasks.profile("near")
        opening = tasks.opening()
        tasks.step(opening, profile, world, capacity, actual, 10)
        world["year"] += 1
        original = deepcopy(opening)
        base = tasks.step(opening.copy(), profile, world, capacity, actual, 10)
        higher = tasks.step(
            opening.copy(),
            profile,
            world,
            capacity,
            actual,
            10,
            order_demand=dict.fromkeys(tasks.USES, 3000),
        )
        self.assertEqual(opening, original)
        self.assertGreater(higher["orders_h"], base["orders_h"])
        for key in ("attempt_h", "installed_h", "saved_h", "gwh", "mm3", "upkeep_m"):
            self.assertEqual(higher[key], base[key])
        with self.assertRaises(ValueError):
            tasks.step(opening.copy(), profile, world, capacity, actual, 10, order_demand={})
