"""Timing, non-anticipation and honest tests of household protection."""

import unittest
from math import fsum
from transition.config import configuration
from transition.continuity import designs, summary, tests
from transition.pathway import run
from transition.pinned.settlement import rollforward, same_production
from transition.public import PHYSICAL
from transition.schedules import SCHEDULES, reference


def path(key="capital", future="normal", trace=False, **kwargs):
    return run(
        future,
        "near",
        "citizen",
        "learning",
        SCHEDULES[key]["change"] | kwargs,
        trace=trace,
    )


class Continuity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capital = path()["annual"]
        cls.protect = path("protect")["annual"]
        cls.bridge = path("bridge", trace=True)
        cls.pause = path("pause", "embargo")["annual"]

    def test_booking_escrow_cannot_buy_goods_or_pay_twice(self):
        rows = self.bridge["annual"]
        self.assertEqual(rows[0]["bridge_deposit_m"], 8000)
        self.assertEqual(rows[0]["bridge_paid_m"], 0)
        self.assertAlmostEqual(rows[0]["capital_m"], self.capital[0]["capital_m"])
        self.assertAlmostEqual(rows[0]["spend_m"] - self.capital[0]["spend_m"], 8000)
        self.assertGreater(rows[0]["redirected_m"], self.capital[0]["redirected_m"])
        self.assertLess(rows[0]["low_secure_h"], self.capital[0]["low_secure_h"])
        self.assertGreater(rows[1]["bridge_paid_m"], 7000)
        self.assertGreater(rows[10]["bridge_return_m"], 500)
        self.assertEqual(rows[10]["bridge_balance_m"], 0)
        self.assertAlmostEqual(
            fsum(a["bridge_paid_m"] + a["bridge_return_m"] for a in rows), 8000
        )
        self.assertEqual(self.bridge["after"]["bridge_balance_m"], 0)
        for a in rows:
            self.assertAlmostEqual(
                a["contribution_m"]
                + a["firm_change_m"]
                + a["tax_m"]
                - a["bridge_paid_m"]
                - a["bridge_return_m"],
                a["change_va_m"],
            )
            self.assertAlmostEqual(
                a["protection_target_m"], a["compensation_m"] + a["compensation_gap_m"]
            )
            self.assertLessEqual(a["bridge_paid_m"], a["compensation_m"] + 1e-7)
            self.assertAlmostEqual(
                a["bridge_deposit_m"] - a["bridge_paid_m"] - a["bridge_return_m"],
                a["escrow_change_m"],
            )
            self.assertLessEqual(a["redirected_m"], a["budget_room_m"] + 1e-6)

    def test_300_months_and_area_counterparts(self):
        months = self.bridge["months"]
        self.assertEqual(len(months), 300)
        records = []
        advances = []
        for i, m in enumerate(months):
            d = m["distribution"]
            records.append(
                dict(
                    period=i,
                    opening=d["bridge_opening_m"],
                    additions=d["bridge_deposit_m"],
                    reductions=d["bridge_paid_m"] + d["bridge_return_m"],
                    closing=d["bridge_balance_m"],
                )
            )
            advances.append(
                dict(
                    period=i,
                    opening=d["opening_advance_m"],
                    additions=d["automation_m"],
                    reductions=d["fee_m"] + d["reserve_used_m"],
                    closing=d["unrecovered_m"],
                )
            )
            self.assertAlmostEqual(
                d["bridge_opening_m"] + m["escrow_change_m"], d["bridge_balance_m"]
            )
            self.assertAlmostEqual(
                d["compensation_m"] + d["compensation_gap_m"], d["protection_target_m"]
            )
            self.assertLess(m["pressure_m"], 1e-6)
        self.assertAlmostEqual(rollforward(records), 0)
        self.assertAlmostEqual(
            rollforward(advances), self.bridge["after"]["unrecovered_m"]
        )
        for i, a in enumerate(self.bridge["annual"]):
            places = self.bridge["areas"][i * 18 : i * 18 + 18]
            for k in (
                "bridge_paid_m",
                "bridge_balance_m",
                "bridge_deposit_m",
                "bridge_return_m",
                "compensation_m",
                "compensation_gap_m",
                "protection_target_m",
            ):
                self.assertAlmostEqual(fsum(r[k] for r in places), a[k])
            for area in places:
                self.assertAlmostEqual(
                    fsum(g["disposable"] * g["weight"] for g in area["groups"]),
                    area["disposable"],
                )

    def test_no_fictitious_funding_or_horizon_windfall(self):
        upper = path("bridge", bridge_m=1e8, bridge_years=30)["annual"]
        self.assertLess(upper[0]["bridge_deposit_m"], 19400)
        self.assertGreater(upper[-1]["bridge_balance_m"], 0)
        low = path("bridge", budget_m=200, service_m=0, bridge_m=1e6)["annual"]
        self.assertLessEqual(low[0]["bridge_deposit_m"], 200)

    def test_shortage_response_uses_only_available_parts_today(self):
        baseline = path("protect", "embargo")["annual"]
        self.assertEqual(self.pause[:7], baseline[:7])
        paused = [a for a in self.pause if a["orders_paused"]]
        self.assertTrue(paused)
        self.assertTrue(all(a["orders_h"] == 0 for a in paused))
        self.assertGreater(paused[0]["automation_gwh"], 0)
        self.assertGreater(self.pause[-1]["orders_h"], 0)
        self.assertGreater(self.pause[-1]["unrecovered_m"], 0)
        self.assertLess(self.pause[-1]["unrecovered_m"], baseline[-1]["unrecovered_m"])
        self.assertAlmostEqual(fsum(a["compensation_gap_m"] for a in self.pause), 0)

    def test_immediate_vs_cumulative_cost(self):
        ref = reference("normal")
        early, later = [
            summary("test", "normal", r, ref) for r in (self.capital, self.protect)
        ]
        self.assertGreater(early["total_compensation_gap_m"], 7000)
        self.assertGreater(later["low_min_h"], early["low_min_h"])
        self.assertGreater(later["low_loss_h"], early["low_loss_h"])
        self.assertTrue(tests(later)["paid_recovered_operating"])

    def test_no_claim_and_no_operation_are_separate(self):
        ref = reference("normal")
        a = tests(summary("ref", "normal", ref, ref))
        self.assertFalse(a["claims"] or a["paid"] or a["operating"])
        zero = path("pause", "overlap")["annual"]
        b = tests(summary("stop", "overlap", zero, reference("overlap")))
        self.assertTrue(b["paid"] and b["recovered"])
        self.assertFalse(b["operating"] or b["clear"] or b["paid_recovered_operating"])

    def test_pace_and_incidence_are_independent(self):
        phase = path("phased")["annual"]
        self.assertLess(phase[0]["orders_h"], self.protect[0]["orders_h"])
        self.assertEqual(phase[5]["rollout_pct"], 100)
        target = path("targeted")["annual"]
        same_production(
            target,
            self.protect,
            (*PHYSICAL, "unrecovered_m", "disposable", "compensation_m"),
        )
        for k in ("low", "carer"):
            self.assertGreater(
                target[1][k + "_disposable"], self.protect[1][k + "_disposable"]
            )
        for k in ("owner", "middle"):
            self.assertLess(
                target[1][k + "_disposable"], self.protect[1][k + "_disposable"]
            )

    def test_incremental_power_limited_and_other_users_lose_it(self):
        original = path("protect", "growth")
        shared = path("shared_grid", "growth", trace=True)
        a, b = original["annual"][-1], shared["annual"][-1]
        self.assertEqual(a["automated_pct"], 0)
        self.assertGreater(b["automated_pct"], 90)
        self.assertAlmostEqual(a["delivered_gwh"], b["delivered_gwh"])
        self.assertAlmostEqual(b["new_power_used_gwh"], b["unmet_gwh"] - a["unmet_gwh"])
        self.assertGreater(b["unmet_gwh"], a["unmet_gwh"])
        for year in shared["annual"]:
            self.assertLessEqual(
                year["new_power_used_gwh"], year["new_power_pool_gwh"] + 1e-6
            )
            self.assertLessEqual(
                year["new_power_pool_gwh"], 0.12 * year["delivered_gwh"] + 1e-6
            )
        for m in shared["months"]:
            self.assertAlmostEqual(
                m["incumbent_served_gwh"]
                + m["power_added_gwh"]
                + m["new_generation_gwh"],
                m["existing_served_gwh"]
                + m["pilot_and_service_gwh"]
                + m["spill_gwh"]
                + m["curtailed_new_gwh"],
            )
        none = path("shared_grid", power_share=0)["annual"]
        self.assertEqual(max(a["new_power_used_gwh"] for a in none), 0)
        self.assertEqual(max(a["automated_pct"] for a in none), 0)

    def test_maintenance_and_distribution_are_different(self):
        a, b = [
            path("protect", "growth", new_supply_share=0.5, hold=x)["annual"][-1]
            for x in [1, 0]
        ]
        self.assertGreater(a["task_deferred_m"], 0)
        self.assertGreater(a["held_m"], 0)
        self.assertEqual(a["dividend_m"], 0)
        self.assertGreater(b["dividend_m"], 0)
        self.assertGreater(b["task_deferred_m"], 0)
        self.assertAlmostEqual(a["automation_gwh"], b["automation_gwh"])

    def test_input_domains_and_unique_designs(self):
        for options in (
            dict(priority_share=1.01),
            dict(bridge_m=-1),
            dict(phase_years=0),
            dict(bridge_years=1.5),
            dict(parts_min=True),
        ):
            with self.assertRaises(ValueError):
                configuration(changes=options)
        configuration(changes={"phase_years": 40, "bridge_m": 1e7})
        self.assertEqual(len(designs()), 720)
        self.assertEqual(len(set(map(str, designs().values()))), 720)
