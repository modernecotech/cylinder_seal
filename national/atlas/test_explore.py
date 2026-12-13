"""Check the local/national joins and the exact data carried in the public reader."""

import json
import unittest
from collections import defaultdict

from atlas import explore


def script(text, name):
    return json.loads(text.split('id="' + name + '">', 1)[1].split("</script>", 1)[0])


class AtlasReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((explore.ROOT / "public.json").read_bytes())
        cls.outline, _ = explore.geography()

    def test_offline_reader_uses_the_same_data(self):
        page = explore.render().decode()
        data = script(page, "data")
        self.assertEqual(data["model"], self.model)
        self.assertEqual(data["geo"], self.outline)
        self.assertEqual(len(data["model"]["rows"]), 12 * 8 * 19 * 3)
        self.assertNotIn("fetch(", page)
        self.assertNotIn("<script src=", page)
        self.assertNotIn("@@", page)
        labels = script(page, "labels")
        for label in [
            "missing",
            "assumed",
            "estimated",
            "observed",
            "safety",
            "debtNote",
            "mapPrompt",
            "national",
            "phasing",
        ]:
            self.assertEqual(len(set(labels[label])), 3)

    def test_national_rows_explain_place_totals(self):
        cases = defaultdict(dict)
        for row in self.model["rows"]:
            key = row["year"], row["future"], row["path"]
            cases[key][row["area"]] = row
        for key, areas in cases.items():
            nation = areas.pop("Iraq")
            self.assertEqual(set(areas), set(self.outline))
            # Local rows are rounded independently to five decimal places.
            for metric in explore.RESULTS:
                if metric.endswith("_pct"):
                    continue
                total = sum(row[metric] for row in areas.values())
                self.assertAlmostEqual(
                    nation[metric], total, delta=0.00011, msg=str((key, metric))
                )
            self.assertAlmostEqual(
                nation["inherited_debt_m"],
                nation["baseline_debt_m"] + nation["debt_m"],
                delta=0.00002,
            )
            self.assertLessEqual(
                nation["floor_pct"],
                min(row["access_pct"] for row in areas.values()) + 0.00001,
            )

    def test_absent_observations_stay_absent(self):
        places = {place["id"]: place for place in self.model["places"]}
        for area in ("Duhok", "Erbil", "Sulaymaniyah"):
            self.assertIsNone(places[area]["wheat_t"])
            self.assertIsNone(places[area]["large_establishments"])
        self.assertEqual(sum(p["residents"] for p in places.values()), 46118793)

    def test_bad_pairings_and_impossible_values_fail(self):
        first, *tail = self.model["rows"]
        for bad, reason in (
            (tail[0], "duplicate"),
            (dict(first, area="unknown"), "unknown"),
            (dict(first, year=2032), "unknown"),
            (dict(first, access_pct=101), "percentage"),
            (dict(first, renewal_m=float("nan")), "renewal_m"),
            (dict(first, limit="missing"), "unrecognised"),
        ):
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                explore.validate(dict(self.model, rows=[bad, *tail]), self.outline)
        with self.assertRaisesRegex(ValueError, "incomplete atlas"):
            explore.validate(dict(self.model, rows=tail), self.outline)

    def test_unmatched_first_order_year_fails(self):
        design = self.model["designs"]["industry"]
        designs = dict(self.model["designs"], industry=dict(design, start={}))
        with self.assertRaisesRegex(ValueError, "order years"):
            explore.validate(dict(self.model, designs=designs), self.outline)


if __name__ == "__main__":
    unittest.main()
