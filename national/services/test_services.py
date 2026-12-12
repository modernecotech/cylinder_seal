"""A paid service, a new order and a late invoice must have different effects."""

import csv
import json
import unittest
from math import fsum
from pathlib import Path
from tempfile import TemporaryDirectory

from household import DESIGN as SURVEY
from model import Data
from renewal.batch import conditions
from services import DESIGN, ROOT, configure
from services.analyse import read
from services.batch import evaluate
from services.case import export, simulate

DESIGN_INCOME = SURVEY["market_income_iqd_person_month"] - SURVEY["imputed_rent_iqd_person_month"]


class PublicServices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Data()
        cls.settings = dict(conditions())
        cls.name = "Local livelihoods"
        cls.ref = cls.case("indexed")
        cls.crisis = cls.case("both", 134)

    @classmethod
    def case(cls, rule, cell=0, path="model", **changes):
        return simulate(cls.base, cls.settings[cell], cls.name, path, rule, **changes)[1]

    def test_budgets_and_region_rollup(self):
        for y in self.ref["annual"]:
            self.assertAlmostEqual(y["cancelled_m"], y["service_order_m"])
            self.assertAlmostEqual(y["service_paid_m"], y["service_target_m"])
            self.assertAlmostEqual(y["service_jobs"], y["funded_extra_m"] * 35 * y["essential"])
            self.assertAlmostEqual(y["lost_build_jobs"], y["cancelled_m"] * 21)
            rows = [r for r in self.ref["regions"] if r["year"] == y["year"]]
            self.assertAlmostEqual(fsum(r["net_jobs"] for r in rows), y["net_jobs"])
            self.assertAlmostEqual(
                fsum(r["household_change_m"] for r in rows),
                y["population"] * y["income"] / 1e6
                - (DESIGN_INCOME * 12 / self.base.fx) * y["population"] / 1e6
                + y["bill_relief"],
            )

    def test_budget_is_not_cash(self):
        y = self.crisis["annual"]
        self.assertTrue(any(0 < r["funded_extra_m"] < r["service_order_m"] for r in y))
        self.assertTrue(any(r["service_gap"] > 0 and r["funded_extra_m"] == 0 for r in y))
        for r in y:
            self.assertAlmostEqual(r["service_jobs"], r["funded_extra_m"] * 35 * r["essential"])
        self.assertTrue(any(m["old_services_settled_m"] > 0 for m in self.crisis["monthly"]))
        for m in self.crisis["monthly"]:
            self.assertAlmostEqual(
                m["service_paid_m"] + m["service_gap_m"],
                self.base.g["services"] / 12 + m["service_order_m"],
            )
            self.assertLessEqual(m["service_arrears_m"], m["arrears_m"] + 1e-6)

    def test_tender_limit_and_brake(self):
        last = 0
        for y in self.crisis["annual"]:
            on = 2030 <= y["year"] <= 2034 or last > 1e-6
            self.assertEqual(y["finance_brake"], on)
            ordinary = self.base.g["investment"] - 1000 - y["rail"]
            self.assertAlmostEqual(y["cancelled_m"], 0.4 * ordinary if on else y["service_order_m"])
            last = y["arrears"]
        compare = self.case("indexed", 134)
        self.assertLess(last, compare["annual"][-1]["arrears"])
        self.assertGreater(
            fsum(y["cancelled_m"] for y in self.crisis["annual"]),
            fsum(y["cancelled_m"] for y in compare["annual"]),
        )

    def test_demography_only_changes_births(self):
        b = configure(self.base, "medium", "indexed")
        self.assertGreater(b.p["defaults"]["birth"], self.base.p["defaults"]["birth"])
        self.assertNotIn("service_rule", self.base.p)
        r = self.case("indexed", path="medium")["annual"]
        self.assertAlmostEqual(r[-2]["population"], DESIGN["medium_residents_2050"], places=5)
        self.assertEqual(r[0]["population"], self.ref["annual"][0]["population"])
        self.assertLess(r[-1]["service_paid_m"], r[-1]["service_target_m"])
        self.assertEqual(r[-1]["service_gap"], 0)

    def test_job_intensity_reverses_job_result(self):
        fixed = self.case("fixed")
        lean = self.case("lean")

        def total(result, key):
            return fsum(y[key] for y in result["annual"])

        self.assertAlmostEqual(total(lean, "cancelled_m"), total(self.ref, "cancelled_m"))
        self.assertLess(total(lean, "employment"), total(fixed, "employment"))
        self.assertGreater(total(self.ref, "employment"), total(fixed, "employment"))
        self.assertLess(total(lean, "committed"), total(self.ref, "committed"))
        self.assertGreater(total(lean, "household_gap"), total(self.ref, "household_gap"))

    def test_nonstandard_order_and_invalid_inputs(self):
        for change in (
            {"cap": 0.41},
            {"cover": -1},
            {"brake": 1},
            {"jobs_m": float("nan")},
            {"jobs_m": True},
            {"unknown": 1},
        ):
            with self.assertRaises(ValueError):
                configure(self.base, "model", "indexed", **change)
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "example"
            export(out, cap=0.08, cover=0.65, jobs_m=23)
            self.assertEqual(json.loads((out / "case.json").read_bytes())["service_rule"]["jobs_m"], 23)

            with (out / "annual.csv").open() as file:
                years = list(csv.DictReader(file))
            self.assertAlmostEqual(
                float(years[-1]["cancelled_m"]), 0.08 * (self.base.g["investment"] - 1000)
            )

    def test_replay_published_stress(self):
        cell = 134
        expected = next(
            r
            for r in read(ROOT / "data/runs.csv")
            if r["cell"] == cell
            and r["package"] == self.name
            and r["population"] == "medium"
            and r["rule"] == "both"
        )
        row, _, _ = evaluate(self.base, (cell, self.settings[cell]), "medium", self.name, "both")
        self.assertEqual(expected, row)
