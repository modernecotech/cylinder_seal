"""Reconcile survey coverage, source units and plant groups independently."""

import csv
import tempfile
import unittest
from math import fsum
from pathlib import Path

from atlas.production import FACILITIES, PATH, load


class Production(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()

    def total(self, key):
        return fsum(r[key] for r in self.rows.values() if r[key] is not None)

    def test_coverage_gaps_are_distinct_from_zero(self):
        self.assertEqual(len(self.rows), 18)
        for key in ("wheat_t", "wheat_2023_t", "large_output_iqd_m"):
            self.assertEqual(
                {area for area, r in self.rows.items() if r[key] is None},
                {"Erbil", "Duhok", "Sulaymaniyah"},
            )
        self.assertIsNone(self.rows["Basra"]["barley_t"])
        self.assertEqual(self.rows["Basra"]["barley_2023_t"], 0)
        self.assertEqual(self.rows["Basra"]["barley_2023_ha"], 155)
        self.assertEqual(self.rows["Wasit"]["wheat_rainfed_t"], 0)

    def test_area_and_irrigation(self):
        nineveh = self.rows["Nineveh"]
        self.assertEqual(nineveh["wheat_ha"], 883_044.75)
        self.assertEqual(nineveh["wheat_rainfed_t"], 955_698)
        self.assertEqual(nineveh["wheat_irrigated_t"], 438_040)
        self.assertEqual(
            self.total("wheat_ha") - self.total("wheat_harvested_ha"), 57_996 / 4
        )
        self.assertEqual(self.total("wheat_t"), 5_234_171)
        self.assertEqual(self.total("wheat_2023_t"), 4_247_726)
        self.assertEqual(self.total("barley_t"), 164_495)
        self.assertEqual(self.total("wheat_rainfed_ha"), 3_141_088 / 4)

    def test_industrial_values_are_million_dinars(self):
        self.assertEqual(self.total("large_establishments"), 941)
        self.assertEqual(
            self.total("large_paid_workers") + self.total("large_unpaid_workers"),
            152_027,
        )
        self.assertEqual(self.rows["Baghdad"]["large_payroll_iqd_m"], 427_431.140)
        self.assertAlmostEqual(self.total("large_sales_iqd_m"), 15_628_326.118)
        difference = self.total("large_output_iqd_m") - self.total("large_inputs_iqd_m")
        self.assertAlmostEqual(difference, 4_870_163.524)

    def test_grouped_capacity_counted_once(self):
        self.assertEqual(self.rows["Nineveh"]["cement_capacity_t"], 5_630_000)
        self.assertIsNone(self.rows["Kirkuk"]["cement_capacity_t"])
        self.assertEqual(self.rows["Sulaymaniyah"]["cement_capacity_t"], 4_900_000)
        self.assertEqual(self.rows["Erbil"]["steel_capacity_t"], 1_900_000)
        self.assertEqual(self.total("steel_capacity_t"), 5_485_000)
        self.assertEqual(self.total("cement_capacity_t"), 24_570_000)
        with FACILITIES.open(encoding="utf-8") as f:
            listed = sum(
                int(r["capacity_t"])
                for r in csv.DictReader(f)
                if r["product"] == "cement"
            )
        self.assertEqual(listed - self.total("cement_capacity_t"), 18_000_000)

    def test_reject_filled_gaps_bad_totals_and_repeated_plants(self):
        crop = PATH.read_text(encoding="utf-8")
        ledger = FACILITIES.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as root:
            file = Path(root) / "candidate.csv"
            for invalid in (
                crop.replace("Duhok,,", "Duhok,0,"),
                crop.replace("1393738", "1393739"),
                crop.replace("249849145", "249849146"),
                crop.replace("Basra,", "Babil,"),
            ):
                file.write_text(invalid, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load(file)
            file.write_text(ledger + ledger.splitlines()[10] + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load(facilities=file)
