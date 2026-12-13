"""Reconstruct household incidence from externally settled money and hours."""

import json
import unittest
from math import fsum

from coupled.living import diagnosis, households
from society.anchors import ROOT

REFERENCE = {"incomes": (1300, 2400, 4500), "dependents": 0.5}
WEEKS = 52e6 * 1.6
TERMS = {
    "income_m": 4290,
    "labour_h": WEEKS * 0.5,
    "care_h": WEEKS * 0.8,
    "service": 0.76,
    "adult_m": 1.6,
    "basket": 1860,
    "ownership": 0.25,
    "travel_h": 3.5,
    "price": 1,
    "baseline_m": 4200,
    "worker_cash_m": 55,
    "owner_cash_m": 85,
    "automation": 0,
}


def example(**changes):
    return households(REFERENCE, **(TERMS | changes))


class HouseholdIncidence(unittest.TestCase):
    def test_no_new_income_or_hours_from_incidence(self):
        for changes in (
            {},
            {
                "worker_cash_m": -120,
                "owner_cash_m": -75,
                "income_m": 3910,
                "labour_h": -WEEKS * 3.2,
                "automation": 0.55,
            },
        ):
            settings = TERMS | changes
            result = example(**changes)
            groups = result["groups"]
            self.assertAlmostEqual(sum(g["weight"] for g in groups), 1)
            for key in (
                "baseline",
                "worker_cash",
                "owner_cash",
                "other_cash",
                "disposable",
                "paid_h",
                "free_h",
                "secure_h",
                "service_care_h",
                "essential_pct",
                "affordable_pct",
            ):
                self.assertAlmostEqual(
                    result[key], fsum(g[key] * g["weight"] for g in groups)
                )
            for key in ("baseline", "worker_cash", "owner_cash"):
                self.assertAlmostEqual(
                    result[key] * settings["adult_m"], settings[key + "_m"]
                )
            self.assertAlmostEqual(
                result["disposable"] * settings["adult_m"], settings["income_m"]
            )
            self.assertAlmostEqual(result["paid_h"], 14 + settings["labour_h"] / WEEKS)
            self.assertAlmostEqual(
                result["service_care_h"] + result["unused_care_h"], 0.8
            )
            for g in groups:
                self.assertAlmostEqual(
                    sum(
                        g[k]
                        for k in ("baseline", "worker_cash", "owner_cash", "other_cash")
                    ),
                    g["disposable"],
                )
                self.assertAlmostEqual(
                    sum(
                        g[k]
                        for k in ("paid_h", "travel_h", "forced_h", "idle_h", "free_h")
                    )
                    + 77,
                    168,
                )
                self.assertAlmostEqual(
                    sum(
                        g[k]
                        for k in (
                            "forced_h",
                            "chosen_care_h",
                            "care_gap_h",
                            "service_care_h",
                        )
                    ),
                    g["care_need_h"],
                )
                self.assertGreaterEqual(g["free_h"], g["chosen_care_h"])
                self.assertAlmostEqual(
                    g["secure_h"], g["free_h"] * g["essential_pct"] / 100
                )

    def test_ownership_reallocates_both_gains_and_losses(self):
        for change in (100, -100):
            private = example(ownership=0, owner_cash_m=change)
            shared = example(ownership=1, owner_cash_m=change)
            self.assertAlmostEqual(private["disposable"], shared["disposable"])
            self.assertEqual(private["groups"][0]["owner_cash"], 0)
            self.assertAlmostEqual(
                private["groups"][-1]["owner_cash"], change / 1.6 / 0.2
            )
            for g in shared["groups"]:
                self.assertAlmostEqual(g["owner_cash"], change / 1.6)
        owner = example(
            income_m=1100, owner_cash_m=-3100, worker_cash_m=0, ownership=0
        )["groups"][-1]
        self.assertLess(owner["disposable"], 0)
        self.assertEqual(owner["affordable_pct"], 0)

    def test_automatic_work_is_already_in_paid_total(self):
        old = example(automation=0, labour_h=0)
        replaced = example(automation=1, labour_h=0)
        lost = example(automation=1, labour_h=-14 * WEEKS)
        self.assertAlmostEqual(old["paid_h"], replaced["paid_h"])
        self.assertGreater(replaced["groups"][0]["paid_h"], old["groups"][0]["paid_h"])
        self.assertEqual(lost["paid_h"], 0)
        self.assertAlmostEqual(lost["idle_h"], 14 * (1 - 0.42))

    def test_relief_saturates_and_time_spent_travelling_is_unavailable(self):
        bare = example(care_h=0)
        help_all = example(care_h=WEEKS * 30)
        self.assertGreater(bare["care_gap_h"], 0)
        self.assertEqual(help_all["forced_h"] + help_all["care_gap_h"], 0)
        self.assertAlmostEqual(help_all["service_care_h"], help_all["care_need_h"])
        self.assertAlmostEqual(help_all["unused_care_h"], 30 - help_all["care_need_h"])
        self.assertAlmostEqual(example(travel_h=0)["free_h"] - example()["free_h"], 3.5)

    def test_basket_service_and_dependency_are_separate(self):
        base = example()
        unavailable = example(service=0)
        dear = example(price=1.3)
        self.assertEqual(unavailable["secure_h"], 0)
        self.assertEqual(unavailable["affordable_pct"], base["affordable_pct"])
        self.assertLess(dear["secure_h"], base["secure_h"])
        self.assertEqual(dear["free_h"], base["free_h"])
        self.assertAlmostEqual(dear["secure_h"], example(basket=1860 * 1.3)["secure_h"])
        more = households(REFERENCE | {"dependents": 1}, **TERMS)
        self.assertAlmostEqual(more["basket_usd"], 1860 * 1.11)
        self.assertGreater(more["care_need_h"], base["care_need_h"])
        self.assertLess(more["secure_h"], base["secure_h"])

    def test_invalid_inputs_do_not_create_money_or_extra_time(self):
        for key, value in (
            ("service", 1.1),
            ("basket", 0),
            ("price", -1),
            ("adult_m", 0),
            ("labour_h", -15 * WEEKS),
            ("ownership", 1.1),
            ("automation", -0.1),
            ("travel_h", -1),
            ("travel_h", 92),
            ("income_m", float("nan")),
            ("care_h", -1),
            ("price", True),
            ("worker_cash_m", float("inf")),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                example(**{key: value})


class MatchedComparison(unittest.TestCase):
    def test_replay_published_paths_and_basket_scale(self):
        evidence = diagnosis()
        conversion = evidence["conversion"]
        self.assertAlmostEqual(
            conversion["default_iqd_person_month"], 130873.59, places=2
        )
        proxy = conversion["base_usd_adult_year"]["food_and_housing"]
        self.assertAlmostEqual(proxy, 2148.88, places=2)
        archive = json.loads((ROOT / "two-iraqs.json").read_bytes())
        published = {(r["profile"], r["year"]): r for r in archive}
        for case, rows in evidence["society_replays"].items():
            future, profile = case.split("/")
            self.assertEqual([r["year"] for r in rows], list(range(2027, 2052)))
            for value in rows[0]["secure_h_if_2027"].values():
                self.assertAlmostEqual(value, rows[0]["secure_h"])
            for r in rows:
                if future == "rapid":
                    stored = published[profile, r["year"]]
                    for key in ("secure_h", "free_h", "disposable"):
                        self.assertAlmostEqual(r[key], stored[key])
                values = r["secure_h_by_basket"]
                costs = conversion["base_usd_adult_year"]
                ordered = [values[key] for key in sorted(costs, key=costs.get)]
                self.assertEqual(ordered, sorted(ordered, reverse=True))
            last = rows[-1]
            self.assertLess(last["secure_h"], rows[0]["secure_h"])
            for held in last["secure_h_if_2027"].values():
                self.assertGreater(held, last["secure_h"])


if __name__ == "__main__":
    unittest.main()
