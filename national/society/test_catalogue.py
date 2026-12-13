"""Service, evidence and shared-boundary tests. No network or installed packages."""

import csv
import tempfile
import unittest
from math import fsum
from pathlib import Path

from society.catalogue import FAMILIES, FIELDS, NUMBERS, PATH, REFERENCES, load, primary


class ActivityCatalogue(unittest.TestCase):
    def test_coverage_and_starter_bundle(self):
        rows = load()
        self.assertEqual(len(rows), 96)
        self.assertEqual(len({r["title"] for r in rows.values()}), 96)
        expected = [(f, i) for f in FAMILIES for i in range(1, 9)]
        self.assertEqual([(r["family"], r["variant"]) for r in rows.values()], expected)
        self.assertEqual([rows[k]["family"] for k in primary()], list(FAMILIES))
        self.assertEqual(
            {k for k, r in rows.items() if r["reference_only"]}, REFERENCES
        )
        for k in REFERENCES:
            self.assertNotIn(k, primary())
            self.assertFalse(
                any(rows[k][field] for field in NUMBERS if field != "life_y")
            )
        for k, r in rows.items():
            self.assertEqual(r["status"], "assumed")
            self.assertGreaterEqual(r["life_y"], 1)
            if k not in REFERENCES:
                self.assertGreater(r["paid_h"] + r["volunteer_h"], 0)
                self.assertTrue(r["evidence"] and r["uncertainty"] and r["unit"])
        for label, total in zip(
            NUMBERS[:7], (4.08, 2.54, 1.93, 23.3, 0.767, 24.63, 2.90), strict=True
        ):
            self.assertAlmostEqual(fsum(rows[i][label] for i in primary()), total)

    def test_custom_subset_and_new_variant(self):
        with PATH.open() as file:
            row = next(csv.DictReader(file))
        alt = row | {
            "id": "care_local",
            "variant": "9",
            "paid_h": "0",
            "volunteer_h": "1",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "local.csv"
            with path.open("w", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows([alt, row])
            rows = load(str(path))
            self.assertEqual(list(rows), ["care_local", "care_visits"])
            self.assertEqual(rows["care_local"]["paid_h"], 0)
            self.assertFalse(rows["care_local"]["reference_only"])
            rows["care_visits"]["paid_h"] = 99
            self.assertNotEqual(load()["care_visits"]["paid_h"], 99)

    def test_no_accidental_duplicates_ambiguous_flags_or_invalid_units(self):
        with PATH.open() as file:
            rows = {r["id"]: r for r in csv.DictReader(file)}
        base = rows["care_visits"]
        pet = rows["cooling_pet_reference"]
        cases = [
            [base, base | {"variant": "9"}],
            [base, base | {"id": "care_local"}],
            [base | {"reference_only": "yes"}],
            [pet | {"reference_only": "false"}],
            [pet | {"paid_h": "2"}],
            [base | {"life_y": "0"}],
            [base | {"life_y": "4.5"}],
            [base | {"automation": "1.01"}],
            [base | {"family": "food"}],
            [base | {"status": "observed"}],
            [base | {"uncertainty": " "}],
            [base | {"power_kwh": "inf"}],
            [base | {"maintenance_usd": "NaN"}],
            [base | {"water_l": "-1"}],
            [],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for i, items in enumerate(cases):
                with self.subTest(case=i), path.open("w", newline="") as file:
                    writer = csv.DictWriter(file, fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerows(items)
                with self.subTest(case=i), self.assertRaises(ValueError):
                    load(path)
            path.write_text("id,family,id\n")
            with self.assertRaises(ValueError):
                load(path)
