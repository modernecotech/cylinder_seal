"""Local results remain checkable without re-running all 10,240 simulations on CI."""

import csv
import unittest

from inputs.transition import RESIDUALS
from sweep.analyse import EPS, check_runs, flags, leaders, read, summarise
from sweep.batch import ROOT, SPEC, one_cell, settings


class NationalGrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(ROOT / "data" / "runs.csv")

    def test_design_and_reference(self):
        self.assertEqual(len(list(settings())), 1024)
        check_runs(self.rows)
        for key, axis in SPEC["axes"].items():
            self.assertEqual(sum(r[key] == axis["levels"][0] for r in self.rows), 5120)

    def test_reject_wrong_comparator_missing_cell_and_false_warning(self):
        for patch in ({"cell": 2}, {"extra_job_years": 1}, {"outcome": "no breach in tested flows"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check_runs([self.rows[0] | patch, *self.rows[1:]])
        with self.assertRaises(ValueError):
            check_runs(self.rows[:-1])

    def test_simultaneous_warnings_are_counted_separately(self):
        row = self.rows[0]
        found = flags(row)
        self.assertEqual(row["outcome"], "continuity breach")
        self.assertTrue(found["continuity breach"])
        self.assertTrue(found["financing breach"])
        self.assertTrue(found["household funding unresolved"])
        self.assertFalse(found["renewal gap"])

    def test_changes_around_zero_are_neutral(self):
        r = self.rows[0]
        results = summarise(
            [r | {"extra_job_years": 1, "extra_bill_relief_m": v} for v in (-2, -EPS, 0, EPS, 2)]
        )
        self.assertEqual(results["positive_jobs_and_relief"], 1)
        self.assertEqual(results["higher_bills"], 1)
        self.assertEqual(results["median_extra_bill_relief_m"], 0)

    def test_rankings_are_matched_by_setting_and_split_ties(self):
        result = leaders(self.rows)
        for k in result[0].keys() - {"package"}:
            self.assertAlmostEqual(sum(r[k] for r in result), 1024)
        sample = [r | {"extra_job_years": 0} for r in self.rows[:10]]
        self.assertEqual([r["extra_job_years"] for r in leaders(sample)], [0.1] * 10)

    def test_published_report_matches_portfolio_and_funding_tables(self):
        report = (ROOT / "README.md").read_text()
        metrics = [
            "extra_job_years",
            "extra_bill_relief_m",
            "extra_imports_m",
            "extra_water_mm3",
            "mean_reliability_change_pp",
            "unreplaced_m",
        ]
        with (ROOT / "data" / "summary.csv").open() as f:
            for row in csv.DictReader(f):
                fields = [row["package"]] + [
                    f"{float(row['median_' + k]):z,.{places}f}"
                    for k, places in zip(metrics, [0, 1, 0, 0, 3, 1], strict=True)
                ]
                self.assertIn("| " + " | ".join(fields) + " |", report)
        with (ROOT / "data" / "funding.csv").open() as f:
            for row in csv.DictReader(f):
                fields = [
                    f"{float(row['oil']):.0%}",
                    f"${float(row['bank_inflow_m']) / 1000:.1f}bn",
                    f"{int(row['arrears']):,}",
                    f"{int(row['service_shortfall']):,}",
                ]
                for k in ("median_peak_arrears_m", "median_closing_arrears_m", "median_closing_debt_m"):
                    value = float(row[k]) / 1000
                    fields.append(f"${value:.1f}bn" if value else "$0")
                self.assertIn("| " + " | ".join(fields) + " |", report)
        pdf = (ROOT / "output/pdf/iraq-transition.pdf").read_bytes()
        self.assertTrue(pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF"))

    def test_replay_opposite_settings_from_model(self):
        # Recompute ten packages under each of two complementary combinations.
        pairs = list(settings())
        for item in (pairs[0], pairs[-1]):
            i = item[0]
            actual, errors = one_cell(item)
            self.assertEqual(set(errors), set(RESIDUALS))
            self.assertLess(max(errors.values()), 1e-5)
            expected = self.rows[(i - 1) * 10 : i * 10]
            for generated, stored in zip(actual, expected, strict=True):
                self.assertEqual({k: ("" if v is None else v) for k, v in generated.items()}, stored)


if __name__ == "__main__":
    unittest.main()
