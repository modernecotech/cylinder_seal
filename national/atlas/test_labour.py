"""Cross-check independent survey tables, units, gaps and atlas joins offline."""

import csv
import tempfile
import unittest
from pathlib import Path

from atlas import labour


class LocalSurveys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.areas = labour.load()

    def test_coverage_and_household_sample(self):
        with labour.AREAS.open(encoding="utf-8") as source:
            self.assertEqual(
                list(self.areas), [r["area"] for r in csv.DictReader(source)]
            )
        self.assertEqual(len(self.areas), 18)
        self.assertEqual(
            sum(r["sample_households"] for r in self.areas.values()), 21582
        )
        for name, r in self.areas.items():
            with self.subTest(area=name):
                self.assertNotIn(None, r.values())
                self.assertLess(r["participation_female"], r["participation"])
                self.assertGreater(r["participation_male"], r["participation"])
                self.assertLessEqual(r["employment_ratio"], r["participation"])
                self.assertLessEqual(
                    r["piped_drinking_share"] + r["ro_drinking_share"],
                    r["improved_drinking_share"] + 0.002,
                )
                self.assertLessEqual(
                    r["food_person_iqd_month"], r["spend_person_iqd_month"]
                )

    def test_lfs_rates_match_separate_counts(self):
        # Table 4 is rounded to one decimal percentage point, T30 to persons.
        for name, r in self.areas.items():
            with self.subTest(area=name):
                active = r["employed_2021"] + r["unemployed_2021"]
                self.assertAlmostEqual(
                    r["participation_2021"],
                    active / r["population_15plus_2021"],
                    delta=0.0005,
                )
                self.assertAlmostEqual(
                    r["unemployment_2021"], r["unemployed_2021"] / active, delta=0.0005
                )
                self.assertLessEqual(
                    r["private_share_2021"] + r["public_share_2021"], 1.00001
                )
        for key, published in {
            "population_15plus_2021": 26091405,
            "employed_2021": 8601078,
            "unemployed_2021": 1703380,
            "public_jobs_2021": 3261293,
            "private_jobs_2021": 5301931,
        }.items():
            self.assertAlmostEqual(
                sum(r[key] for r in self.areas.values()), published, delta=2
            )

    def test_two_sources_and_distinct_denominators(self):
        duhok = self.areas["Duhok"]
        self.assertEqual(duhok["hours"], 63.7)
        self.assertEqual(duhok["hours_90plus_share"], 0.159)
        self.assertEqual(duhok["participation"], 0.434)
        self.assertEqual(duhok["participation_2021"], 0.396)
        self.assertEqual(duhok["participation_female_2021"], 0.094)
        self.assertEqual(self.areas["Nineveh"]["neet_2021"], 0.538)
        baghdad = self.areas["Baghdad"]
        self.assertEqual(baghdad["income_person_iqd_month"], 173800)
        self.assertEqual(baghdad["income_household_iqd_month"], 995000)
        self.assertEqual(baghdad["spend_person_iqd_month"], 273000)
        self.assertEqual(baghdad["food_person_iqd_month"], 93400)
        self.assertEqual(baghdad["government_share"], 0.404)
        self.assertEqual(baghdad["public_share"], 0.032)
        self.assertAlmostEqual(baghdad["employment_ratio"], 0.369 * (1 - 0.123))
        basra = self.areas["Basra"]
        self.assertEqual(basra["piped_drinking_share"], 0.05)
        self.assertEqual(basra["ro_drinking_share"], 0.901)
        self.assertEqual(basra["improved_drinking_share"], 1)

    def test_grid_includes_nonusers_and_excludes_backup(self):
        # Duhok bins include 0.3% nonusers. No generator hours enter this mean.
        duhok = self.areas["Duhok"]
        self.assertEqual(duhok["shared_generator_share"], 0.962)
        self.assertEqual(duhok["grid_24h_share"], 0)
        self.assertAlmostEqual(duhok["grid_hours_day"], 9.0315)
        for r in self.areas.values():
            self.assertLessEqual(0, r["grid_hours_low"])
            self.assertLessEqual(r["grid_hours_high"], 24)
            self.assertAlmostEqual(
                2 * r["grid_hours_day"], r["grid_hours_low"] + r["grid_hours_high"]
            )

    def test_missing_is_not_zero_and_malformed_inputs_fail(self):
        with labour.PATH.open(encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "alternative.csv"

            def scenario(**changes):
                with path.open("w", encoding="utf-8", newline="") as target:
                    writer = csv.DictWriter(target, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerow(rows[0] | changes)
                    writer.writerows(rows[1:])
                return labour.load(path)["Duhok"]

            row = scenario(
                participation_pct="", hours="", grid_1_2_pct="", pipe_indoor_pct=""
            )
            for key in (
                "participation",
                "hours",
                "employment_ratio",
                "grid_hours_day",
                "piped_drinking_share",
            ):
                self.assertIsNone(row[key])
            self.assertEqual(row["grid_24h_share"], 0)
            for bad in (
                {"area": "Nineveh"},
                {"area": "nowhere"},
                {"hours": "nan"},
                {"participation_pct": "125"},
                {"hours": "169"},
                {"grid_1_2_pct": "30"},
            ):
                with self.subTest(change=bad), self.assertRaises(ValueError):
                    scenario(**bad)
