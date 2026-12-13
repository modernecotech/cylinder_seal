"""Reconstruct budgets from annual service, household and area records."""

import unittest
from collections import Counter
from math import fsum

from society.anchors import anchor
from society.catalogue import REFERENCES, load
from society.economy import simulate
from society.policy import bundle, resolve, schedule


def weighted(rows, key):
    return fsum(r["weight"] * r[key] for r in rows)


class SocietyAccounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rapid = anchor("rapid")
        cls.stress = anchor("compound")
        cls.shared = simulate(cls.rapid, "shared", trace=True)
        cls.stressed = simulate(cls.stress, "shared", trace=True)

    def test_equal_output_can_mask_losses(self):
        private = simulate(self.rapid, "private", trace=True)
        for a, b in zip(private, self.shared, strict=True):
            self.assertEqual(a["backdrop"], b["backdrop"])
            self.assertAlmostEqual(a["auto_pct"], b["auto_pct"])
        first, second = private[-1], self.shared[-1]
        self.assertAlmostEqual(first["output"], second["output"])
        self.assertGreater(second["low_cash"], first["low_cash"])
        self.assertGreater(second["carer_secure_h"], first["carer_secure_h"])
        self.assertGreater(second["essential_pct"], first["essential_pct"])
        self.assertLess(second["inequality"], first["inequality"])
        self.assertLess(
            second["groups"][-1]["disposable"], first["groups"][-1]["disposable"]
        )
        self.assertGreater(second["levy_m"], first["levy_m"])
        self.assertGreater(second["unmet_m"], first["unmet_m"])

    def test_annual_money_reconciles_without_double_counting_service_wages(self):
        for history in (self.shared, self.stressed):
            totals = Counter()
            for row in history:
                b, flow, contracts = row["backdrop"], row["annual"], row["contracts"]
                adults = b["adult_m"]
                revenue = flow["levy_m"] + flow["grants_m"]
                uses = fsum(
                    flow[k]
                    for k in ("service_m", "transition_m", "topup_m", "unspent_m")
                )
                self.assertAlmostEqual(revenue, uses)
                self.assertAlmostEqual(
                    flow["service_m"], adults * fsum(c["cash"] for c in contracts)
                )
                # The protected amount includes the full inherited payroll and pensions.
                low, other, owner = b["incomes"]
                base = 0.175 * low + 0.625 * other + 0.20 * owner
                protected = max(0.55 * adults * base, b["salaries_m"] + b["pensions_m"])
                income = protected + (base * adults - protected) * row["output"] / 100
                self.assertAlmostEqual(
                    flow["unmet_m"],
                    fsum(
                        flow[k]
                        for k in ("income_gap_m", "care_budget_gap_m", "delivery_gap_m")
                    ),
                )
                households = adults * weighted(row["groups"], "disposable")
                payroll = 4 * adults * fsum(c["paid_h"] for c in contracts)
                spending = (
                    households
                    + flow["service_m"]
                    - payroll
                    + flow["equipment_m"]
                    + flow["unspent_m"]
                )
                self.assertAlmostEqual(income + flow["grants_m"], spending, places=6)
                totals.update(flow)
                for k in flow:
                    self.assertAlmostEqual(totals[k], row[k])
                self.assertGreaterEqual(flow["unspent_m"], -1e-7)

    def test_care_and_time_are_partitioned_within_each_week(self):
        uses = (
            "study_h",
            "recreation_h",
            "social_h",
            "enterprise_h",
            "chosen_care_h",
            "unassigned_h",
        )
        for history in (self.shared, self.stressed):
            for row in history:
                self.assertEqual(len(row["groups"]), 4)
                self.assertAlmostEqual(
                    weighted(row["groups"], "secure_h"), row["secure_h"]
                )
                for g in row["groups"]:
                    allocated = fsum(
                        g[k]
                        for k in (
                            "paid_h",
                            "idle_h",
                            "forced_h",
                            "free_h",
                            "programme_volunteer_h",
                        )
                    )
                    self.assertAlmostEqual(allocated + 77, 168)
                    self.assertAlmostEqual(fsum(g[k] for k in uses), g["free_h"])
                    care = fsum(
                        g[k]
                        for k in (
                            "service_care_h",
                            "chosen_care_h",
                            "forced_h",
                            "care_gap_h",
                        )
                    )
                    self.assertAlmostEqual(care, g["care_need_h"])
                    self.assertAlmostEqual(
                        g["secure_h"], g["essential_pct"] * g["free_h"] / 100
                    )
                    self.assertGreaterEqual(
                        min(g[k] for k in g if k.endswith("_h")), -1e-8
                    )

    def test_stress_respects_power_water_and_material_limits(self):
        policy = resolve("shared")
        self.assertLess(self.stressed[-1]["auto_pct"], self.shared[-1]["auto_pct"])
        self.assertLess(self.stressed[-1]["output"], self.shared[-1]["output"])
        self.assertLess(
            self.stressed[-1]["habitat_pct"], self.shared[-1]["habitat_pct"]
        )
        for row in self.stressed:
            b, flow, contracts = row["backdrop"], row["annual"], row["contracts"]
            adults = b["adult_m"]
            # National totals multiply physical quantities per adult by millions of adults.
            for field, unit in (
                ("materials_kt", "material_kg"),
                ("water_m3", "water_m3"),
            ):
                self.assertAlmostEqual(
                    flow[field], adults * fsum(c[unit] for c in contracts)
                )
            self.assertLessEqual(
                flow["water_m3"], policy["water"] * b["wet"] * adults + 1e-7
            )
            self.assertLessEqual(
                flow["materials_kt"], policy["materials"] * adults / b["cost"] + 1e-7
            )
            self.assertLessEqual(
                flow["power_gwh"], policy["energy"] * adults * b["reliability"] + 1e-7
            )
            self.assertLessEqual(
                fsum(c["power_kwh"] for c in contracts) * adults,
                flow["power_gwh"] + 1e-7,
            )

    def test_power_loss_recovery_and_no_free_automation(self):
        off = simulate(self.rapid, "shared", {"energy": 0})
        for field in (
            "equipment_m",
            "power_gwh",
            "service_m",
            "auto_pct",
            "culture_h",
            "learning_h",
        ):
            self.assertEqual(off[field], 0)
        weak = simulate(self.rapid, "shared", {"energy": 1})
        self.assertGreater(weak["auto_pct"], 0)
        self.assertLess(weak["auto_pct"], self.shared[-1]["auto_pct"])
        restored = simulate(
            self.rapid,
            "shared",
            {"paths": {"energy": [[2027, 0], [2030, 0], [2031, 125]]}},
            trace=True,
        )
        self.assertEqual(restored[3]["annual"]["service_m"], 0)
        self.assertGreater(restored[4]["annual"]["service_m"], 0)
        self.assertGreater(restored[4]["auto_pct"], 0)
        expensive = simulate(self.rapid, "shared", {"equipment_cost": 1000})
        self.assertEqual(expensive["auto_pct"], 0)
        self.assertGreater(expensive["service_m"], 0)

    def test_an_unfunded_floor_cannot_pay_transfers(self):
        changes = {"levy": 0, "grant": 0, "floor": 3000}
        none = simulate(self.rapid, "shared", changes)
        self.assertGreater(none["unmet_m"], 0)
        for k in ("grants_m", "levy_m", "transition_m", "topup_m", "service_m"):
            self.assertEqual(none[k], 0)
        grant = simulate(self.rapid, "shared", changes | {"grant": 150})
        self.assertGreater(grant["low_cash"], none["low_cash"])
        self.assertGreater(grant["topup_m"], 0)
        self.assertGreater(grant["unmet_m"], 0)
        self.assertAlmostEqual(
            grant["grants_m"], 150 * fsum(y["adult_m"] for y in self.rapid["years"])
        )
        self.assertAlmostEqual(
            grant["grants_m"], grant["transition_m"] + grant["topup_m"], places=6
        )

    def test_no_consent_no_volunteer_hours_and_paid_work_remains_possible(self):
        settings = {"volunteering": 0, "local": 0, "portfolio": {"cooling_filters": 1}}
        paid = simulate(self.rapid, "mixed", settings)
        self.assertEqual(paid["programme_volunteer_h"], 0)
        self.assertGreater(paid["service_m"], 0)
        volunteers = simulate(
            self.rapid, "mixed", settings | {"portfolio": {"civic_stewards": 1}}
        )
        self.assertEqual(volunteers["programme_volunteer_h"], 0)
        self.assertEqual(volunteers["service_m"], 0)

    def test_regional_redistribution_preserves_national_results(self):
        histories = [
            simulate(self.rapid, "shared", {"geography": g}, trace=True)
            for g in (-1, 1)
        ]
        for a, b in zip(*histories, strict=True):
            self.assertEqual(len(a["regions"]), len(self.rapid["areas"]))
            for row in (a, b):
                self.assertAlmostEqual(fsum(r["weight"] for r in row["regions"]), 1)
                for k in ("secure_h", "essential_pct"):
                    self.assertAlmostEqual(weighted(row["regions"], k), row[k])
                for r in row["regions"]:
                    self.assertTrue(0 <= r["essential_pct"] <= 100)
            self.assertEqual(a["groups"], b["groups"])
            changes = [
                x["essential_pct"] - y["essential_pct"]
                for x, y in zip(a["regions"], b["regions"], strict=True)
            ]
            self.assertLess(min(changes), 0)
            self.assertGreater(max(changes), 0)

    def test_treated_land_enters_after_an_establishment_period(self):
        prior = None
        for row in self.shared:
            site = row["site"]
            self.assertAlmostEqual(
                fsum(site[k] for k in ("healthy_ha", "pending_ha", "degraded_ha")),
                1800000,
            )
            if prior is None:
                self.assertEqual(site["established_ha"], 0)
            else:
                self.assertAlmostEqual(
                    prior["pending_ha"], site["established_ha"] + site["failed_ha"]
                )
                self.assertAlmostEqual(
                    site["healthy_ha"],
                    prior["healthy_ha"] - site["loss_ha"] + site["established_ha"],
                )
            prior = site
        self.assertGreater(fsum(r["site"]["established_ha"] for r in self.shared), 0)

    def test_profiles_and_dated_paths_validate_related_choices(self):
        for bad in (
            {"public": 0.9, "worker": 0.2},
            {"study": 1, "social": 0.4},
            {"week": 169},
            {"levy": float("nan")},
            {"care": True},
            {"price": "uncosted"},
            {"variant": 0},
            {"allocation": "missing"},
            {"geography": -1.5},
            {"mystery": 1},
            {"paths": {"worker": [[2027, 0.91]]}},
            {"paths": {"week": [[2030, 30], [2029, 20]]}},
            {"paths": {"variant": [[2027, 5]]}},
            {"paths": {"energy": [[2052, 42]]}},
        ):
            with self.subTest(settings=bad), self.assertRaises(ValueError):
                schedule("mixed", bad)
        path = schedule("mixed", {"paths": {"week": [[2029, 30], [2031, 20]]}})
        self.assertEqual([p["week"] for p in path[:6]], [40, 40, 30, 25, 20, 20])
        self.assertEqual(path[-1]["week"], 20)
        self.assertEqual(resolve("mixed")["week"], 40)
        with self.assertRaises(ValueError):
            resolve("no_profile")

    def test_activities_keep_the_same_boundary_under_different_ownership(self):
        book = load()
        repair = {"portfolio": {"circular_repair": 1}}
        self.assertEqual(
            bundle(resolve("shared", repair), book),
            bundle(resolve("private", repair), book),
        )
        for key in (*REFERENCES, "unknown"):
            with self.assertRaises(ValueError):
                bundle(resolve("mixed", {"portfolio": {key: 1}}), book)
        for bad in (
            {"care_visits": 0.9},
            {"care_visits": True},
            {"care_visits": -0.2, "culture_music": 1.2},
        ):
            with self.assertRaises(ValueError):
                bundle(resolve("mixed", {"portfolio": bad}), book)

    def test_independent_contracts_only_stop_when_their_own_inputs_run_out(self):
        terms = {
            "local": 0,
            "grant": 100,
            "volunteering": 0,
            "portfolio": {"cooling_filters": 0.4, "culture_music": 0.6},
        }
        linked = simulate(self.rapid, "mixed", terms)
        separate = simulate(
            self.rapid, "mixed", terms | {"delivery": "independent"}, trace=True
        )
        self.assertEqual(linked["service_m"], 0)
        self.assertGreater(separate[-1]["service_m"], 0)
        for y in separate:
            filters, music = y["contracts"]
            self.assertEqual(music["delivered"], 0)
            self.assertGreater(filters["delivered"], 0)
            self.assertAlmostEqual(
                y["annual"]["service_m"], filters["cash"] * y["backdrop"]["adult_m"]
            )
            self.assertEqual(y["programme_volunteer_h"], 0)
