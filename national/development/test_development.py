"""Economic identities, matched interventions and preservation of published studies."""

import ast
import csv
import io
from releases import artifact
import json
import unittest
from copy import deepcopy
from hashlib import sha256
from math import fsum

from engine import NATIONAL, profiles
from inputs.transition import RESIDUALS
from model import Data

from . import ROOT, SPEC, run
from .publish import annual


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = run("continuation", "central")
        cls.country = run("citizen", "central")
        cls.automation = run("automate", "central")
        cls.manual = run("diversify", "central")
        cls.stress = run("citizen", "shock")

    def test_same_country_once(self):
        reference = profiles.run(Data())
        self.assertEqual(reference, self.base)
        for result in (self.country, self.automation, self.manual, self.stress):
            self.assertEqual(len(result["monthly"]), 300)
            for r in result["monthly"]:
                self.assertTrue(all(abs(r[k + "_residual"]) < 1e-5 for k in RESIDUALS))
            for year, reference in zip(result["annual"], self.base["annual"], strict=True):
                self.assertEqual(year["rail"], reference["rail"])
                self.assertEqual(year["ceiling"], 0)

    def test_national_counterparties(self):
        for i, (y, ref) in enumerate(zip(annual(self.country), annual(self.base), strict=True)):
            self.assertAlmostEqual(y["revenue"] - ref["revenue"], y["tax"])
            self.assertAlmostEqual(
                self.country["annual"][i]["exports"] - self.base["annual"][i]["exports"],
                y["exports"],
            )
            transactions = [r for r in self.country["transactions"] if r["year"] == y["year"]]
            for label, field in (
                ("subscriptions", "paid_in"),
                ("lending", "loan"),
                ("distributions", "dividend"),
                ("principal", "principal"),
            ):
                self.assertAlmostEqual(
                    fsum(r["usd_m"] for r in transactions if r["item"] == "plant " + label),
                    y[field],
                )
            people = self.country["households"][4 * i : 4 * i + 3]
            self.assertAlmostEqual(
                sum(r["plant_return_usd_person"] * r["people"] for r in people) / 1e6, y["dividend"]
            )
            self.assertAlmostEqual(
                sum(r["income_usd_person"] * r["people"] for r in people) / y["population"],
                self.country["annual"][i]["income"],
            )
            power = sum(m["production_gwh"] for m in self.country["monthly"][12 * i : 12 * i + 12])
            self.assertAlmostEqual(power, y["power"])

    def test_business_books(self):
        for result in (self.country, self.manual, self.stress):
            stock = {}
            for r in result["projects"]:
                self.assertEqual(stock.get(r["id"], 0), r["stock"])
                stock[r["id"]] = r["closing"]
                self.assertLessEqual(r["units"], min(r["orders"], r["available"]))
                self.assertAlmostEqual(r["units"] * r["price"] / 1e6, r["sales"])
                self.assertAlmostEqual(r["domestic"] + r["exports"], r["sales"])
                self.assertAlmostEqual(
                    r["operating"],
                    sum(
                        r[k]
                        for k in ("supplies", "wages", "utilities", "upkeep", "lease", "teaching")
                    ),
                )
                self.assertAlmostEqual(
                    r["closing"], r["stock"] - r["wear"] + r["investment"] - r["impairment"]
                )
                self.assertAlmostEqual(
                    r["debt"], r["debt_open"] + r["loan"] - r["principal"] - r["writeoff"]
                )
                self.assertAlmostEqual(
                    r["cash"],
                    r["opening_cash"]
                    + r["loan"]
                    + r["paid_in"]
                    + r["sales"]
                    - r["operating"]
                    - r["investment"]
                    - r["principal"]
                    - r["interest"]
                    - r["dividend"]
                    - r["tax"],
                )
                self.assertAlmostEqual(sum(r["claims"]), r["closing"] + r["cash"] - r["debt"])
                self.assertAlmostEqual(sum(r["payouts"]), r["dividend"])
                self.assertAlmostEqual(r["sorted_t"], r["recovered_t"] + r["rejects_t"])
                self.assertAlmostEqual(r["places"] * 120 / 1e6, r["teaching"])
                if r["profit"] <= 0 or r["reinvest"] < r["wear"] - 1e-7:
                    self.assertEqual(r["dividend"], 0)

    def test_automation_and_ownership_can_be_isolated(self):
        private = list(annual(self.automation))[-1]
        citizen = list(annual(self.country))[-1]
        manual = list(annual(self.manual))[-1]
        coop = list(annual(run("cooperative", "central")))[-1]
        self.assertLess(private["wages"], manual["wages"])
        self.assertGreater(private["power"], manual["power"])
        self.assertEqual(private["claims_low"], 0)
        self.assertAlmostEqual(citizen["claims_low"], citizen["equity"] * 0.175)
        self.assertAlmostEqual(coop["distributions_low"], coop["dividend"] * 0.48)
        self.assertLess(private["low"], citizen["low"])
        self.assertLess(citizen["low"], coop["low"])
        # A 2028 payout affects orders only in 2029.
        for a, b in zip(self.automation["projects"][3:6], self.country["projects"][3:6]):
            self.assertEqual(a["sales"], b["sales"])
        self.assertGreater(
            self.country["projects"][6]["orders"], self.automation["projects"][6]["orders"]
        )

    def test_grid_and_downside(self):
        grid = list(annual(run("citizen", "grid")))
        central = list(annual(self.country))
        self.assertGreater(grid[-1]["exports"], central[-1]["exports"])
        self.assertGreater(grid[-1]["tax"], central[-1]["tax"])
        self.assertGreater(central[-1]["closing"], central[0]["closing"])
        stress = list(annual(self.stress))
        self.assertEqual(stress[:3], central[:3])
        self.assertEqual(stress[-1]["closures"], 2)
        self.assertGreater(stress[3]["losses_low"], 0)
        self.assertGreater(stress[3]["writeoff"], 0)
        self.assertGreater(max(y["arrears"] for y in stress), 0)
        self.assertEqual(
            sum(y["months_unpaid"] for y in stress),
            sum(m["arrears_m"] > 1e-6 for m in self.stress["monthly"]),
        )
        self.assertGreater(stress[-1]["places"], 0)
        self.assertEqual(stress[-1]["recovered_t"], 0)

    def test_no_credit_and_no_buyers(self):
        spec = deepcopy(SPEC)
        spec["policy"]["credit"] = 0
        result = run("citizen", "central", spec)
        self.assertEqual({r["status"] for r in result["projects"]}, {"credit"})
        self.assertEqual(list(annual(result)), list(annual(self.base)))
        spec = deepcopy(SPEC)
        spec["lines"][0]["buyers"] = 0
        result = run("diversify", "central", spec)
        self.assertEqual(result["projects"][0]["status"], "margin")
        self.assertEqual(sum(x["sales"] for x in result["projects"] if x["id"] == "dates"), 0)
        spec["owners"]["private"] = [0, 1, 1]
        with self.assertRaisesRegex(ValueError, "ownership"):
            run("diversify", "central", spec)

    def test_published_walkthrough(self):
        row = self.manual["projects"][3]
        self.assertEqual((row["year"], row["id"]), (2028, "dates"))
        self.assertEqual(round(row["units"]), 69444)
        self.assertEqual(round(row["sales"], 2), 47.04)
        self.assertEqual(round(row["closing"], 2), 79.47)
        self.assertEqual(round(row["cash"], 2), 11.13)
        for result, payroll, income in (
            (self.manual, 19.05, 818.63),
            (self.automation, 6.20, 818.39),
            (self.country, 6.20, 818.89),
        ):
            y = list(annual(result))[-1]
            self.assertEqual(round(y["wages"], 2), payroll)
            self.assertEqual(round(y["low"], 2), income)

    def test_reader_has_one_record_for_every_selection(self):
        html = artifact("development/index.html").decode()
        bundle = json.loads(html.split('id="data">')[1].split("</script>")[0])
        self.assertEqual(bundle["spec"], SPEC)
        with io.StringIO(artifact("development/annual.csv").decode()) as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 375)
        for row in rows:
            s = bundle["scenarios"][row["future"]][row["plan"]]
            y = s["years"][int(row["year"]) - 2027]
            self.assertEqual({k: float(row[k]) for k in y}, y)
            self.assertEqual(len(s["firms"]), 0 if row["plan"] == "continuation" else 75)


class Consolidation(unittest.TestCase):
    def test_no_study_imports_in_common_calculations(self):
        studies = set(
            "adaptive atlas choices coupled household renewal services society "
            "sweep synergy transition upkeep".split()
        )
        sources = list((NATIONAL / "engine").rglob("*.py"))
        sources.extend(
            NATIONAL / name
            for name in ("model.py", "finance.py", "industry.py", "delivery.py", "people.py")
        )
        for path in sources:
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Import):
                    names = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    names = [node.module]
                else:
                    continue
                for name in names:
                    self.assertNotIn(name.split(".")[0], studies, str(path))

    def test_published_results_match_571ff11(self):
        # The source manifests must change when code moves. These hashes only cover outputs.
        for path, expected in json.loads((ROOT / "published.json").read_text()).items():
            saved = json.loads((NATIONAL / path).read_bytes())
            outputs = {
                k: saved[k]
                for k in ("outputs", "tables", "raw", "derived", "row_sha256", "continuity")
                if k in saved
            }
            actual = sha256(json.dumps(outputs, sort_keys=True).encode()).hexdigest()
            self.assertEqual(actual, expected, path)
