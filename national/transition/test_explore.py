"""Exercise the reader's data contract without rerunning the national simulation."""

import json
import re
import unittest
from itertools import product

from transition import explore
from transition.schedules import SCHEDULES


def fixture():
    columns = ("future", "policy", "level", "research", "year")
    series = ("futures", "policies", "levels", "research")
    values = product(*(explore.AXES[k] for k in series), explore.YEARS)
    template = dict.fromkeys(explore.FIELDS, 0) | dict.fromkeys(explore.SCORES)
    rows = [template | dict(zip(columns, path, strict=True)) for path in values]
    return explore.AXES | {"rows": rows}


def schedules(rows):
    extra = dict.fromkeys(explore.PROTECTION, 0)
    yearly = [
        row | extra | {"schedule": name}
        for name in SCHEDULES
        for row in rows
        if row["level"] == "near" and row["research"] == "learning"
    ]
    return {"schedules": SCHEDULES, "rows": yearly}


class Reader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture()
        cls.rows = cls.data["rows"]
        cls.schedules = schedules(cls.rows)

    def test_offline_selection_and_history(self):
        html = explore.render(self.data, self.schedules).decode()
        self.assertIn('<html lang="en">', html)
        self.assertNotRegex(html, r'<script[^>]*\bsrc=|\bfetch\(|@@\w+@@|id="language"')
        ids = re.findall(r'\bid="([\w-]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual(set(re.findall(r'href="#([\w-]+)"', html)), set(ids))
        values = html.split('id="data" type="application/json">', 1)[1].split(
            "</script>", 1
        )[0]
        self.assertEqual(json.loads(values), self.data)
        self.assertEqual(len(self.rows), 9000)
        panel = json.loads(
            html.split('id="schedules" type="application/json">', 1)[1].split(
                "</script>", 1
            )[0]
        )
        self.assertEqual(len(panel["rows"]), 5250)
        for row in panel["rows"]:
            self.assertEqual(row["schedule"] == "capital", "secure_h" not in row)
            self.assertLessEqual(explore.PROTECTION, row.keys())

    def test_schedule_reconciliation(self):
        rows = self.schedules["rows"]
        for change, reason in [
            ({"secure_h": 1}, "reference history"),
            ({"compensation_gap_m": 5}, "income protection"),
            ({"bridge_paid_m": 7}, "bridge payment"),
            ({"ref_low_secure_h": 19}, "no-automation references"),
            ({"research": "partner"}, "assumptions"),
            ({"low_disposable": None}, "invalid value"),
        ]:
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                explore.schedule_panel(
                    self.data, self.schedules | {"rows": [rows[0] | change, *rows[1:]]}
                )
        for edited, reason in [
            ({"rows": rows[:-1]}, "incomplete schedule"),
            ({"rows": [rows[0], rows[0]]}, "repeated schedule"),
            ({"schedules": SCHEDULES | {"protect": {}}}, "descriptions"),
        ]:
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                explore.schedule_panel(self.data, self.schedules | edited)

    def test_survey_context_and_census(self):
        places = explore.places()
        self.assertEqual(sum(p[0] for p in places.values()), 46118793)
        self.assertEqual(places["Baghdad"], [9780429, 42.9, 1.6])

    def test_partial_or_repeated_paths_and_unmatched_assumptions(self):
        with self.assertRaisesRegex(ValueError, "incomplete public history"):
            explore.validate(self.data | {"rows": self.rows[:-1]})
        with self.assertRaisesRegex(ValueError, "repeated"):
            explore.validate(self.data | {"rows": [self.rows[0], *self.rows[:-1]]})
        with self.assertRaisesRegex(ValueError, "description"):
            explore.validate(self.data | {"levels": {"near": "Guaranteed"}})

    def test_inconsistent_or_incomplete_results(self):
        for change, reason in [
            ({"cell_ready": 2}, "invalid cell qualification"),
            ({"cell_orders_mwh": 1}, "unqualified"),
            ({"failed": 2}, "failed trials"),
            ({"secure_h": None}, "invalid value"),
            ({"salt_score": float("inf")}, "invalid value"),
        ]:
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                explore.validate(self.data | {"rows": [self.rows[0] | change]})
        with self.assertRaisesRegex(ValueError, "missing measures"):
            explore.validate(
                self.data
                | {"rows": [{k: v for k, v in self.rows[0].items() if k != "paid_h"}]}
            )
