"""Verify that the public comparisons preserve both geography and matched assumptions."""

import json
import unittest
from collections import defaultdict

from coupled import explore


class CoupledReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((explore.ROOT / "public.json").read_bytes())
        cls.geo, _ = explore.geography()

    def test_offline_data_and_languages(self):
        page = explore.render().decode()
        payload = json.loads(page.split('id="data">', 1)[1].split("</script>", 1)[0])
        model = payload["model"]
        columns = model.pop("columns")
        area = columns["local"].index("area")
        model["rows"] = [
            dict(
                zip(
                    columns["national" if row[area] == "Iraq" else "local"],
                    row,
                    strict=True,
                )
            )
            for row in model["rows"]
        ]
        self.assertEqual(model, self.model)
        self.assertEqual(payload["geo"], self.geo)
        self.assertEqual(len(self.model["rows"]), 12 * 4 * 19 * 5)
        self.assertIn(2034, payload["years"])
        self.assertEqual(payload["matches"]["baghdad"], "reference")
        self.assertEqual(payload["matches"]["freeze"], "linked")
        self.assertNotIn("fetch(", page)
        self.assertNotIn("<script src=", page)
        self.assertNotIn("@@DATA@@", page)
        labels = explore.labels_from(page)
        for key in (
            "deltaNote",
            "peopleNote",
            "legacyNote",
            "timeNote",
            "mapNote",
            "before",
            "save",
        ):
            self.assertEqual(len(set(labels[key])), 3)

    def test_all_places_reconcile(self):
        sets = defaultdict(dict)
        for r in self.model["rows"]:
            sets[r["case"], r["future"], r["year"]][r["area"]] = r
        total_population = sum(p["residents"] for p in self.model["places"])
        weight = {
            p["id"]: p["residents"] / total_population for p in self.model["places"]
        }
        for key, places in sets.items():
            national = places.pop("Iraq")
            self.assertEqual(set(places), set(self.geo))
            for field in (
                "spend_m",
                "debt_m",
                "contribution_m",
                "displaced_m",
                "renewal_m",
                "food_t",
                "care_h",
                "healthy_ha",
                "worker_h",
                "lost_h",
                "diverted_gwh",
            ):
                # Published snapshots round each area to six decimal places.
                self.assertAlmostEqual(
                    national[field],
                    sum(p[field] for p in places.values()),
                    delta=0.000012,
                    msg=str((key, field)),
                )
            for field in ("service_pct", "secure_h", "disposable", "essential_pct"):
                self.assertAlmostEqual(
                    national[field],
                    sum(p[field] * weight[area] for area, p in places.items()),
                    delta=0.000002,
                    msg=str((key, field)),
                )

    def test_candidate_data_cannot_silently_change_two_inputs(self):
        new = []
        for row in self.model["cases"]:
            if row["id"] == "cheaper":
                row = dict(row, settings=dict(row["settings"], loan_share=0.93))
            new.append(row)
        with self.assertRaisesRegex(ValueError, "sensitivity pair"):
            explore.validate(dict(self.model, cases=new), self.geo)

    def test_no_missing_duplicate_or_non_finite_rows(self):
        first, *tail = self.model["rows"]
        for replacement, pattern in (
            (tail[-1], "duplicate"),
            (dict(first, year=2033), "unknown"),
            (dict(first, secure_h=float("nan")), "secure_h"),
            (dict(first, care_h=None), "care_h"),
            (dict(first, service_pct=110), "percentage"),
        ):
            with (
                self.subTest(pattern=pattern),
                self.assertRaisesRegex(ValueError, pattern),
            ):
                explore.validate(dict(self.model, rows=[replacement, *tail]), self.geo)
        with self.assertRaisesRegex(ValueError, "incomplete comparison"):
            explore.validate(dict(self.model, rows=tail), self.geo)

    def test_pilot_measures_do_not_describe_other_places(self):
        for row in self.model["rows"]:
            name = row["area"]
            if name == "Iraq":
                continue
            if name != "Nineveh":
                self.assertEqual(row["food_t"], 0)
            if name != "Dhi Qar":
                self.assertEqual(row["healthy_ha"], 0)
            if name != "Baghdad":
                self.assertEqual(row["care_places"], 0)
            if name not in ("Dhi Qar", "Baghdad"):
                self.assertEqual(row["participants"], 0)


if __name__ == "__main__":
    unittest.main()
