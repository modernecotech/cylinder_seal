"""Atlas register integrity, source coverage and geographic accounting."""

import csv
import io
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from atlas import evidence, labour, production
from atlas.register import register


class Inventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with evidence.DEST.open(encoding="utf-8", newline="") as f:
            cls.rows = list(csv.DictReader(f))
        cls.area = {
            (r["location"], r["field"]): r for r in cls.rows if r["kind"] == "area"
        }

    def test_rebuild_and_read_only_check(self):
        self.assertEqual(evidence.DEST.read_bytes(), evidence.render())
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "altered.csv"
            dest.write_bytes(b"stale copy")
            with (
                patch.object(evidence, "DEST", dest),
                patch("sys.argv", ["atlas.evidence", "--check"]),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as error,
            ):
                evidence.main()
            self.assertNotEqual(error.exception.code, 0)
            self.assertEqual(dest.read_bytes(), b"stale copy")

    def test_provenance_and_complete_governorate_join(self):
        required = {
            "version",
            "kind",
            "domain",
            "field",
            "unit",
            "status",
            "source",
            "year",
            "uncertainty",
            "source_doc",
        }
        for r in self.rows:
            self.assertTrue(all(r[k] for k in required))
            self.assertIn(r["status"], {"observed", "estimated", "assumed", "unknown"})
            self.assertEqual(r["value"] == "", r["status"] == "unknown")
            self.assertEqual(r["version"], evidence.VERSION)
        self.assertEqual(
            Counter(r["kind"] for r in self.rows),
            {"area": len(self.area), "climate_input": 19, "facility_reference": 23},
        )
        jobs, plants = labour.load(), production.load()
        self.assertEqual({area for area, _ in self.area}, set(jobs))
        for area, observations in jobs.items():
            for key, value in (observations | plants[area]).items():
                entry = self.area[area, key]
                self.assertEqual(entry["value"], "" if value is None else str(value))
            for key in ("rail_share", "visitor_index", "heat", "road_km", "account"):
                self.assertEqual(self.area[area, key]["status"], "assumed")
            self.assertEqual(self.area[area, "residents"]["status"], "observed")
            self.assertEqual(self.area[area, "grid_hours_day"]["status"], "estimated")
            self.assertEqual(self.area[area, "hours"]["unit"], "h/week")
            self.assertEqual(
                self.area[area, "income_person_iqd_month"]["unit"], "IQD/person/month"
            )
            self.assertEqual(
                self.area[area, "large_payroll_iqd_m"]["unit"], "million IQD"
            )
        self.assertEqual(self.area["Basra", "barley_t"]["status"], "unknown")
        self.assertEqual(self.area["Basra", "barley_2023_t"]["value"], "0")
        self.assertEqual(self.area["Basra", "barley_2023_t"]["year"], "2023")

    def test_joined_inputs_agree_with_inventory(self):
        # Compare only actual model inputs. Supplementary months and design
        # fields can remain available as context without driving the model.
        locations = {r["id"]: r for r in register()}
        for (area, key), entry in self.area.items():
            place = locations[area]
            if key not in place:
                continue
            expected = entry["value"] or None
            if isinstance(place[key], (int, float)):
                expected = float(expected)
            self.assertEqual(place[key], expected, (area, key))
        for area, place in locations.items():
            self.assertEqual(
                place["summer"], float(self.area[area, "sunlight_jul"]["value"])
            )
            self.assertEqual(
                place["winter"], float(self.area[area, "sunlight_jan"]["value"])
            )

    def test_separate_reference_geography_and_plants(self):
        scores = {
            r["location"]: float(r["value"])
            for r in self.rows
            if r["kind"] == "climate_input"
        }
        self.assertEqual(scores["Sulaymaniyah"], 0.14320986)
        self.assertEqual(scores["Halabja"], 0.1682238)
        self.assertEqual(
            float(self.area["Sulaymaniyah", "cvi"]["value"]), scores["Halabja"]
        )
        self.assertNotIn(("Halabja", "residents"), self.area)
        refs = {
            r["reference"]: r for r in self.rows if r["kind"] == "facility_reference"
        }
        with production.FACILITIES.open(encoding="utf-8", newline="") as f:
            self.assertEqual({r["id"] for r in csv.DictReader(f)}, set(refs))
        assigned = []
        for (area, key), row in self.area.items():
            if not key.endswith("_capacity_t") or not row["reference"]:
                continue
            ids = row["reference"].split("|")
            assigned.extend(ids)
            self.assertTrue(
                all(
                    refs[k]["location"] == area and refs[k]["field"] == key for k in ids
                )
            )
            self.assertEqual(int(row["value"]), sum(int(refs[k]["value"]) for k in ids))
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertEqual(set(refs) - set(assigned), {"C1", "C3", "P09"})
        self.assertEqual(refs["P09"]["location"], "")

    def test_energy_sums_only_covered_zones(self):
        sales = {area: r for (area, key), r in self.area.items() if key == "sales_mwh"}
        self.assertEqual(
            {k for k, r in sales.items() if r["status"] == "unknown"},
            {"Erbil", "Duhok", "Sulaymaniyah"},
        )
        self.assertEqual(
            sum(int(r["value"]) for r in sales.values() if r["value"]), 67468788
        )
        self.assertEqual(int(sales["Basra"]["value"]), 5358671 + 4287538)
        self.assertEqual(int(sales["Dhi Qar"]["value"]), 2467512 + 1568424)
        self.assertIn("North of Nasiriyah", sales["Dhi Qar"]["reference"])
        solar = [r for r in self.area.values() if r["domain"] == "solar"]
        self.assertEqual(len(solar), 18 * 13)
        self.assertTrue(
            all(r["status"] == "estimated" and r["unit"] == "kWh/m²/day" for r in solar)
        )
        self.assertEqual(float(self.area["Duhok", "sunlight_jan"]["value"]), 2.4372)
        self.assertEqual(self.area["Duhok", "sunlight"]["year"], "2001–2025")
