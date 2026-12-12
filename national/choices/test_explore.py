"""Reconcile the offline page with the published national comparisons."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from choices import ROOT
from choices.explore import PAIRS, records, render


class Reader(unittest.TestCase):
    def test_cases_units_and_language_labels(self):
        source = render().decode()
        raw = source.split('id="payload">', 1)[1].split("</script>", 1)[0]
        data = json.loads(raw)
        self.assertEqual([x["id"] for x in data], list(PAIRS))
        self.assertEqual(data, records(ROOT / "data"))
        self.assertIn('lang="ckb"', source)
        self.assertIn('lang="ar"', source)
        self.assertNotIn("<script src=", source)
        self.assertNotIn("fetch(", source)
        for row in data:
            for a, b, delta in row["measures"].values():
                self.assertAlmostEqual(b - a, delta)
            self.assertTrue(row["changes"])

    def test_reject_wrong_control_and_changed_outcome(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "changes.csv"
            changes = (ROOT / "data" / path.name).read_bytes()
            (root / "results.csv").write_bytes((ROOT / "data/results.csv").read_bytes())
            path.write_bytes(
                changes.replace(b"fx_loan,fx_owner,", b"fx_loan,reference,")
            )
            with self.assertRaisesRegex(ValueError, "wrong control"):
                records(root)
            path.write_bytes(changes)
            target = root / "results.csv"
            lines = target.read_text().splitlines()
            field = lines[0].split(",").index("first_workshop_m")
            for index, line in enumerate(lines):
                if line.startswith("fx_loan,"):
                    cells = line.split(",")
                    cells[field] = "1"
                    lines[index] = ",".join(cells)
            target.write_text("\n".join(lines))
            with self.assertRaisesRegex(ValueError, "incorrect difference"):
                records(root)

    def test_distribution_and_funding_claims(self):
        pairs = {r["id"]: r["measures"] for r in records(ROOT / "data")}
        loan = pairs["fx_loan"]
        self.assertGreater(loan["first_workshop_m"][2], 0)
        self.assertAlmostEqual(loan["first_national_fx_m"][1], 0)
        self.assertGreater(loan["closing_unpaid_term_m"][2], 0)
        self.assertGreater(pairs["linked_crews"]["chain_job_years"][2], 0)
        self.assertLess(pairs["linked_crews"]["shop_job_years"][2], 0)
        self.assertGreater(pairs["infra_loan"]["infra_interest_m"][2], 0)
        self.assertLess(pairs["chain_unfunded"]["chain_shade_m2"][2], 0)
        quality = pairs["chain_rejects"]
        waste = quality["chain_waste_t"]
        area = quality["chain_shade_m2"]
        self.assertLess(waste[2], 0)
        self.assertGreater(waste[1] / area[1], waste[0] / area[0])
        self.assertGreater(pairs["exposure_full"]["public_m"][2], 0)
        self.assertLess(pairs["exposure_full"]["job_years"][2], 0)
        shared = pairs["combined_proportional"]
        self.assertLess(shared["lapsed_m"][2], 0)
        self.assertGreater(shared["workshop_lapsed_m"][2], 0)
