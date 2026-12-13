"""Regression checks for the English-only offline national comparison."""

import json
import re
import unittest
from copy import deepcopy

from adaptive import explore


class AdaptiveReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((explore.ROOT / "public.json").read_bytes())

    def test_offline_snapshot_matches_public_history(self):
        html = (explore.ROOT / "index.html").read_bytes()
        self.assertEqual(html, explore.render())
        text = html.decode("utf-8")
        self.assertNotIn("@@DATA@@", text)
        self.assertNotRegex(text, r"<script[^>]+\bsrc\s*=|\bfetch\(")
        embedded = json.loads(text.split('id="data">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(embedded, self.data)
        ids = re.findall(r'\bid="([A-Za-z]+)"', text)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(set(re.findall(r'href="#([A-Za-z]+)"', text)) <= set(ids))
        self.assertIn('<html lang="en">', text)
        self.assertNotIn('id="language"', text)
        self.assertNotIn('$("language")', text)
        labels = json.loads(text.split('id="labels">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(labels["save"], "Save brief")
        self.assertTrue(all(isinstance(label, str) for label in labels.values()))
        # Every product/route is retained, including years with no admissible bid.
        rows = embedded["rows"]
        self.assertTrue(any(r["options"] == 0 and r["delivery_pct"] > 0 for r in rows))
        self.assertTrue(any(r["options"] > len(explore.PRODUCTS) for r in rows))

    def test_missing_or_duplicate_history_rejected(self):
        d = self.data
        with self.assertRaisesRegex(ValueError, "missing scenario results"):
            explore.validate(d | {"rows": d["rows"][:-1]})
        with self.assertRaisesRegex(ValueError, "duplicate scenario result"):
            explore.validate(d | {"rows": [d["rows"][0], *d["rows"]]})

    def test_comparison_uses_a_shared_world_and_event_dates(self):
        rows = self.data["rows"].copy()
        first = rows[0]
        rows[0] = first | {"world": first["world"] | {"oil": 0.4}}
        with self.assertRaisesRegex(ValueError, "different conditions"):
            explore.validate(self.data | {"rows": rows})
        schedule = deepcopy(self.data["worlds"])
        schedule["breakthrough"]["2044"] = {"domestic": False}
        with self.assertRaisesRegex(ValueError, "event schedule"):
            explore.validate(self.data | {"worlds": schedule})

    def test_missing_values_and_false_options_rejected(self):
        rows = self.data["rows"]
        row = rows[0]
        for change, msg in [
            ({"options": row["options"] + 1}, "option count"),
            ({"delivery_pct": 101}, "invalid percentage"),
            ({"compute_pct": None}, "non-finite"),
            ({"routes": row["routes"] | {"pumps": "unknown"}}, "supply route"),
            ({"tech_m": float("nan")}, "non-finite"),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, msg):
                explore.validate(self.data | {"rows": [row | change, *rows[1:]]})


if __name__ == "__main__":
    unittest.main()
