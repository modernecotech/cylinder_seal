"""Behaviour at the limits of household liquidity, coverage and redistribution."""

import csv
import json
import tempfile
import unittest
from math import fsum
from pathlib import Path

from household import GROUPS, ROOT, configure, coverage
from household.analyse import read
from household.batch import evaluate
from household.case import export, simulate
from model import Data
from model import simulate as national
from renewal.batch import conditions


class Household(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Data()
        cls.settings = dict(conditions())
        cls.examples = {
            k: simulate(cls.base, cls.settings[0], "Local livelihoods", k)[1]
            for k in ("matched", "bands", "regional", "redirect", "guarded")
        }

    def test_classification_does_not_create_income(self):
        d = self.base
        self.assertEqual(coverage(d, "original", 1)["difference_iqd"], 47300)
        self.assertEqual(coverage(d, "spending", 1)["difference_iqd"], 49300)
        rejected = coverage(d, "both", 1)
        self.assertEqual(rejected["difference_iqd"], coverage(d, "gross", 1)["difference_iqd"])
        self.assertAlmostEqual(rejected["max_share"], 0.51268268836)
        self.assertLess(rejected["residual_private_m"], -10308)
        with self.assertRaisesRegex(ValueError, "exceeds reported receipts"):
            configure(d, "regional", share=0.52)
        for k in (True, -0.001, 0.201, float("nan")):
            with self.assertRaises(ValueError):
                configure(d, "redirect", shift=k)
        for k in ("tight", "regional"):
            x = configure(d, k)
            self.assertAlmostEqual(
                x.income,
                x.private_income
                + x.g["salary"]
                + x.g["pensions"]
                + x.g["transfers"] * x.p["transfer_cash_share"],
            )
        self.assertNotIn("wallets", d.p)
        self.assertEqual(d.a["household"]["monthly_income_iqd_person"], 201300)

    def test_no_invisible_interhousehold_loan(self):
        cases = self.examples
        self.assertAlmostEqual(
            cases["matched"]["annual"][0]["household_gap"], cases["bands"]["annual"][0]["household_gap"]
        )
        pooled, banded = (cases[r]["households"][0] for r in ("matched", "bands"))
        self.assertGreater(banded["unmet_usd_person"], pooled["unmet_usd_person"])
        regional = cases["regional"]
        self.assertGreater(
            regional["annual"][0]["household_gap"], cases["bands"]["annual"][0]["household_gap"] + 300
        )
        self.assertGreater(regional["monthly"][-1]["savings_m"], 6000)
        self.assertTrue(all(m["household_gap_m"] > 0 for m in regional["monthly"]))
        self.assertEqual(len(regional["wallets"]), 16200)
        self.assertEqual({r["group"] for r in regional["wallets"]}, set(GROUPS))

    def test_savings_and_public_counterparties(self):
        x = self.examples["guarded"]
        prev = {}
        for m in x["monthly"]:
            i = (m["year"] - 2027) * 12 + m["month"] - 1
            rows = x["wallets"][i * 54 : (i + 1) * 54]
            for r in rows:
                k = r["area"], r["group"]
                if i:
                    self.assertAlmostEqual(r["opening_m"], prev[k])
                self.assertAlmostEqual(r["spent_m"], min(r["target_m"], r["opening_m"] + r["income_m"]))
                self.assertAlmostEqual(r["closing_m"] + r["spent_m"], r["income_m"] + r["opening_m"])
                prev[k] = r["closing_m"]
            for k, v in [
                ("target_m", "cash_target_m"),
                ("gap_m", "household_gap_m"),
                ("spent_m", "actual_purchases_m"),
                ("closing_m", "savings_m"),
            ]:
                self.assertAlmostEqual(fsum(r[k] for r in rows), m[v])
            self.assertAlmostEqual(m["household_cash_change_m"], 0)
        for k, multiplier in [("transfers", 0.4), ("transfers outside household coverage", 0.6)]:
            self.assertAlmostEqual(
                fsum(p["usd_m"] for p in x["transactions"] if p["item"] == k),
                self.base.g["transfers"] * multiplier * 25,
            )

    def test_transfer_bound_and_lagged_demand(self):
        x = self.examples["guarded"]
        self.assertGreater(sum(m["redirected_m"] for m in x["monthly"]), 0)
        for i in range(0, len(x["wallets"]), 3):
            low, middle, high = x["wallets"][i : i + 3]
            self.assertEqual(middle["redirect_m"], 0)
            self.assertEqual(low["redirect_m"], -high["redirect_m"])
            self.assertLessEqual(low["redirect_m"], max(0, high["receipts_m"] - high["target_m"]))
            self.assertLessEqual(
                low["redirect_m"], max(0, low["target_m"] - low["receipts_m"] - low["opening_m"])
            )
        a, b = (self.examples[k]["annual"] for k in ("regional", "guarded"))
        self.assertEqual(a[0]["paid_care_places"], b[0]["paid_care_places"])
        self.assertGreater(b[0]["actual_spending"], a[0]["actual_spending"])
        self.assertGreater(b[1]["paid_care_places"], a[1]["paid_care_places"])
        self.assertLess(b[1]["contract"], a[1]["contract"])
        self.assertGreater(
            sum(r["gap_m"] for r in self.examples["redirect"]["wallets"] if r["group"] == GROUPS[-1]),
            sum(r["gap_m"] for r in x["wallets"] if r["group"] == GROUPS[-1]) + 9000,
        )

    def test_regional_rollup_with_positive_distributions(self):
        d = self.base
        result = national(d, "Storage", "Worker ownership", {"audited": True, "performance": 1.6})
        y = result["annual"][0]
        self.assertGreater(min(y["dividend"], y["worker"]), 0)
        self.assertAlmostEqual(
            sum(r["household_change_m"] for r in result["regions"] if r["year"] == 2027),
            (y["income"] - d.income * 1e6 / d.a["census"]["people"]) * y["population"] / 1e6
            + y["bill_relief"],
        )
        eligible = y["population"] - y["children"]
        self.assertAlmostEqual(
            eligible * result["households"][0]["eligible_dividend_usd"] / 1e6, y["dividend"]
        )

    def test_export_and_published_case(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "example"
            export(out, 530, "Local livelihoods", "guarded", shift=0.03)
            self.assertEqual(
                json.loads((out / "case.json").read_text())["wallet_rule"], ["area", 0.03, True]
            )
            with (out / "wallets.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 16200)
            with self.assertRaises(FileExistsError):
                export(out, 0, "Continuation", "release")
        i = 530
        b = None
        selected = {
            r["package"]: r
            for r in read(ROOT / "data/runs.csv")
            if r["cell"] == i and r["rule"] == "guarded"
        }
        for name in ("Continuation", "Storage + Trade and reuse"):
            row, _, _, b = evaluate(self.base, (i, self.settings[i]), name, "guarded", b)
            self.assertEqual(row, selected[name])
