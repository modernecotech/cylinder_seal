"""The public comparison must preserve the numbers and qualifications of each case."""

import json
import unittest

from society import explore


def payload(text, key):
    return json.loads(text.split('id="' + key + '">', 1)[1].split("</script>", 1)[0])


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((explore.ROOT / "public.json").read_bytes())

    def test_embedded_results_and_paths(self):
        text = explore.render().decode()
        data = payload(text, "data")
        self.assertEqual(len(data["rows"]), 120)
        for key in self.source:
            self.assertEqual(data[key], self.source[key])
        self.assertEqual(
            data["drivers"], json.loads((explore.ROOT / "futures.json").read_bytes())
        )
        self.assertEqual(set(data["policy"]), set(self.source["profiles"]))
        self.assertNotIn("<script src=", text)
        self.assertNotIn("fetch(", text)
        self.assertNotIn("@@DATA@@", text)
        self.assertIn('setPair(["private","shared"],"rapid")', text)
        self.assertIn('setPair(["private","commons","dividend"],"rapid")', text)
        for key in (
            "definition",
            "examples",
            "caution",
            "ledger",
            "geography",
            "units",
            "save",
        ):
            self.assertEqual(len(set(payload(text, "labels")[key])), 3)

    def test_displayed_accounts(self):
        for row in self.source["rows"]:
            self.assertAlmostEqual(
                row["unmet_m"],
                row["income_gap_m"] + row["care_budget_gap_m"] + row["delivery_gap_m"],
                places=5,
            )
            self.assertAlmostEqual(
                row["levy_m"] + row["grants_m"],
                row["unspent_m"]
                + row["transition_m"]
                + row["service_m"]
                + row["topup_m"],
                places=5,
            )
            for field in explore.COHORT:
                self.assertAlmostEqual(
                    sum(g["weight"] * g[field] for g in row["groups"]),
                    row[field],
                    places=5,
                )
            for group in row["groups"]:
                self.assertAlmostEqual(
                    group["free_h"],
                    sum(
                        group[k]
                        for k in (
                            "study_h",
                            "recreation_h",
                            "enterprise_h",
                            "social_h",
                            "unassigned_h",
                            "chosen_care_h",
                        )
                    ),
                    places=5,
                )

    def test_misaligned_records_rejected(self):
        rows = self.source["rows"]
        first = rows[0]
        for invalid, reason in (
            (dict(first, groups=list(reversed(first["groups"]))), "groups"),
            (dict(first, regions=first["regions"][1:]), "regions"),
            (dict(first, secure_h=first["free_h"] + 1), "secure time"),
            (dict(first, care_gap_h=float("nan")), "care_gap_h"),
            (dict(first, public_pct=70, worker_pct=50), "ownership"),
            (rows[-1], "duplicate"),
        ):
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                explore.validate(dict(self.source, rows=[invalid, *rows[1:]]))
        with self.assertRaisesRegex(ValueError, "missing society comparison"):
            explore.validate(dict(self.source, rows=rows[1:]))

    def test_incompatible_target_rejected(self):
        self.source["rows"][0]["care_pct"] += 1
        with self.assertRaisesRegex(ValueError, "inconsistent care"):
            explore.assumptions(self.source)


if __name__ == "__main__":
    unittest.main()
