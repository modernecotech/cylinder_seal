"""Match national stocks, flows and public claims to the same 300 months."""

import csv
import io
from releases import artifact
import json
import unittest
from copy import deepcopy
from hashlib import sha256
from math import fsum, ulp

from inputs.transition import RESIDUALS
from model import Data

from . import NETWORK, ROOT, integrated
from .publish import annual


class LinkedEconomy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {plan: integrated(plan, "central") for plan in NETWORK["plans"]}
        cls.shock = integrated("inclusive", "shock")
        cls.rows = {plan: list(annual(result)) for plan, result in cls.runs.items()}

    def test_one_country(self):
        for result in [*self.runs.values(), self.shock]:
            self.assertEqual(len(result["monthly"]), 300)
            for m in result["monthly"]:
                for key in (*RESIDUALS, "bank"):
                    self.assertLess(abs(m[key + "_residual"]), 1e-5)
            for i, row in enumerate(annual(result)):
                homes = result["households"][4 * i : 4 * i + 3]
                wallets = result["wallets"][36 * i : 36 * i + 36]
                regions = result["regions"][18 * i : 18 * i + 18]
                y = result["annual"][i]
                self.assertEqual(y["rail"], self.runs["baseline"]["annual"][i]["rail"])
                receipts = fsum(h["people"] * h["income_usd_person"] for h in homes) / 1e6
                self.assertAlmostEqual(receipts, y["income"] * y["population"] / 1e6)
                self.assertAlmostEqual(receipts, fsum(w["income_m"] for w in wallets))
                self.assertAlmostEqual(row["spending"], fsum(w["spent_m"] for w in wallets))
                self.assertAlmostEqual(row["investment"], fsum(r["enterprise_m"] for r in regions))
                self.assertAlmostEqual(
                    row["payouts"],
                    fsum(h["people"] * h["plant_return_usd_person"] for h in homes) / 1e6,
                )
                self.assertAlmostEqual(
                    row["power"] + row["task_power"],
                    fsum(r["load_change_gwh"] for r in regions)
                    - fsum(
                        r.get("process", 0) - r.get("saving", 0) + r.get("visit_power", 0)
                        for r in result["firms"]
                        if r["year"] == row["year"]
                    ),
                )

    def test_savings_convert_to_capital_once(self):
        result = self.runs["inclusive"]
        a, b = self.rows["baseline"][0], self.rows["inclusive"][0]
        self.assertAlmostEqual(b["subscription"], 961.06)
        self.assertAlmostEqual(
            b["loan"] + b["paid_in"], b["investment"] * (1 + NETWORK["policy"]["buffer"])
        )
        self.assertLess(b["high_spent"], a["high_spent"])
        self.assertAlmostEqual(
            fsum(w["opening_m"] for w in result["wallets"][:3]) + b["subscription"],
            Data().p["household_savings_m"],
        )
        self.assertEqual(
            self.runs["baseline"]["wallets"][0]["opening_m"], result["wallets"][0]["opening_m"]
        )
        payments = [
            r
            for r in result["transactions"]
            if r["item"] in ("plant subscriptions", "task capital")
        ]
        self.assertEqual(
            {(r["year"], r["month"], r["payer"]) for r in payments if r["usd_m"]},
            {(2027, 1, "household reserves")},
        )
        self.assertAlmostEqual(fsum(r["usd_m"] for r in payments), b["subscription"])
        bad = deepcopy(NETWORK)
        bad["policy"]["seed"] = 1300
        with self.assertRaisesRegex(ValueError, "opening household reserves"):
            integrated("machines", "central", bad)

    def test_iraqi_supplier_and_import_fallback(self):
        for result in (self.runs["inclusive"], self.shock):
            for i, y in enumerate(annual(result)):
                firms = result["projects"][7 * i : 7 * i + 7]
                dates, milk, hub = firms[:3]
                self.assertAlmostEqual(hub["orders"], dates["units"] * 0.7 + milk["units"] * 0.45)
                self.assertAlmostEqual(hub["sales"], y["local_haul"])
                self.assertAlmostEqual(
                    hub["orders"] * 72 / 1e6, y["local_haul"] + y["foreign_haul"]
                )
                self.assertAlmostEqual(
                    y["final_sales"],
                    sum(y[k] for k in ("new_demand", "replaced", "displaced_sales", "exports")),
                )
                self.assertAlmostEqual(y["rival_wages"], 0.24 * y["displaced_sales"])
                self.assertAlmostEqual(y["rival_tax"], 0.015 * y["displaced_sales"])
                for r in firms:
                    self.assertAlmostEqual(
                        r["operating"],
                        fsum(
                            r[k]
                            for k in (
                                "supplies",
                                "utilities",
                                "wages",
                                "upkeep",
                                "lease",
                                "teaching",
                                "stewardship",
                            )
                        ),
                    )
                    self.assertAlmostEqual(fsum(r["claims"]), r["equity"])
                    self.assertAlmostEqual(
                        r["stock"] + r["investment"] - r["wear"] - r["impairment"], r["closing"]
                    )
        self.assertGreater(self.rows["inclusive"][1]["foreign_haul"], 0)

    def test_displacement_changes_the_wider_economy(self):
        # Hold prices and volume fixed in the first trading year. Change only prior suppliers.
        spec = deepcopy(NETWORK)
        for line in spec["lines"]:
            line["import_market"] = 0
        domestic = list(annual(integrated("linked", "central", spec)))[1]
        original = self.rows["linked"][1]
        formerly_imported = original["replaced"]
        self.assertGreater(formerly_imported, 0)
        self.assertAlmostEqual(original["final_sales"], domestic["final_sales"])
        self.assertAlmostEqual(
            domestic["national_imports"] - original["national_imports"], formerly_imported
        )
        self.assertAlmostEqual(
            original["jobs"] - domestic["jobs"], formerly_imported * 0.24 * 1e6 / 8700
        )
        self.assertAlmostEqual(original["revenue"] - domestic["revenue"], formerly_imported * 0.015)
        self.assertGreater(original["low"], domestic["low"])

    def test_task_reserve_and_protection(self):
        for result in (self.runs["inclusive"], self.shock, integrated("machines", "chips")):
            balance = 0
            for y in annual(result):
                self.assertAlmostEqual(balance, y["task_open"])
                balance += (
                    y["seed"]
                    + y["lost_pay"]
                    - y["task_cost"]
                    - y["task_tax"]
                    - y["task_return"]
                    - y["compensation"]
                )
                self.assertAlmostEqual(balance, y["task_reserve"])
                self.assertLessEqual(y["compensation"], y["protection_due"])
                self.assertGreaterEqual(y["task_open"] + y["seed"] + 1e-7, y["task_cost"])
                self.assertLessEqual(y["task_rate"], 1)
                self.assertAlmostEqual(y["lost_pay"], y["saved_hours"] * 8700 / 1600e6)
        years = self.rows["inclusive"]
        self.assertEqual(years[0]["lost_pay"], 0)
        self.assertGreater(years[1]["compensation"], 0)
        self.assertLess(years[1]["compensation"], years[1]["protection_due"])
        self.assertEqual(years[6]["compensation"], 0)
        self.assertGreater(years[1]["chosen"], 0)
        self.assertLess(
            list(annual(integrated("inclusive", "chips")))[-1]["task_rate"], years[-1]["task_rate"]
        )

    def test_matched_choices(self):
        private, shared, protected, inclusive = (
            self.rows[p] for p in ("machines", "shared", "protected", "inclusive")
        )
        self.assertEqual(private[1]["sales"], shared[1]["sales"])
        self.assertEqual(private[1]["task_return"], shared[1]["task_return"])
        self.assertLess(private[1]["low"], shared[1]["low"])
        self.assertLess(shared[1]["low"], protected[1]["low"])
        self.assertAlmostEqual(
            shared[1]["task_return"], protected[1]["task_return"] + protected[1]["compensation"]
        )
        self.assertGreater(inclusive[-1]["access"], protected[-1]["access"])
        self.assertGreater(inclusive[-1]["security"], protected[-1]["security"])
        self.assertAlmostEqual(inclusive[-1]["services"], inclusive[-1]["cancelled"])
        self.assertLess(inclusive[1]["low"], self.rows["baseline"][1]["low"])
        self.assertGreater(inclusive[-1]["low"], self.rows["baseline"][-1]["low"])

    def test_site_lag_and_failure(self):
        full = self.rows["inclusive"]
        self.assertGreater(full[1]["pending_ha"], 0)
        self.assertEqual(full[1]["established_ha"], 0)
        self.assertAlmostEqual(full[2]["established_ha"], full[1]["pending_ha"] * 0.67)
        self.assertAlmostEqual(full[1]["backlog"], full[0]["backlog"] + 48 - full[1]["maintained"])
        stressed = list(annual(self.shock))
        self.assertEqual(full[:3], stressed[:3])
        self.assertEqual(stressed[3]["closures"], 5)
        self.assertGreater(stressed[3]["writeoff"], 0)
        self.assertGreater(stressed[3]["losses_low"], 0)
        self.assertLess(stressed[-1]["healthy_ha"], full[-1]["healthy_ha"])
        self.assertGreater(stressed[-1]["backlog"], full[-1]["backlog"])

    def test_income_sources_match_receipts_and_jobs(self):
        bands = ("low", "middle", "high")
        keys = (
            "base",
            "enterprise",
            "competitors",
            "tasks",
            "services",
            "other",
            "protection",
            "ownership",
        )
        for result in [*self.runs.values(), self.shock]:
            for i, row in enumerate(annual(result)):
                homes = result["households"][4 * i : 4 * i + 3]
                for band, home in zip(bands, homes, strict=True):
                    self.assertAlmostEqual(
                        fsum(row[f"{band}_{key}_usd"] for key in keys), home["income_usd_person"]
                    )
                totals = {
                    key: fsum(
                        row[f"{band}_{key}_usd"] * home["people"]
                        for band, home in zip(bands, homes, strict=True)
                    )
                    / 1e6
                    for key in keys
                }
                self.assertAlmostEqual(totals["tasks"], row["support"] - row["lost_pay"])
                self.assertAlmostEqual(totals["enterprise"], row["wages"])
                self.assertAlmostEqual(totals["competitors"], -row["rival_wages"])
                self.assertAlmostEqual(totals["protection"], row["compensation"])
                self.assertAlmostEqual(totals["ownership"], row["payouts"])
        self.assertEqual(self.rows["machines"][1]["low_ownership_usd"], 0)
        self.assertGreater(self.rows["shared"][1]["low_ownership_usd"], 0)

    def test_transition_budget_and_inherited_commitments(self):
        base = self.rows["baseline"]
        stress = list(annual(self.shock))
        for rows in [*self.rows.values(), stress]:
            arrears = 0
            for i, row in enumerate(rows):
                self.assertAlmostEqual(
                    row["obligations"],
                    sum(
                        row[k]
                        for k in ("revenue", "net_borrowing", "draw_buffer", "arrears_change")
                    ),
                )
                self.assertAlmostEqual(row["arrears"], arrears + row["arrears_change"])
                arrears = row["arrears"]
                if i:
                    self.assertAlmostEqual(
                        row["national_debt"] - rows[i - 1]["national_debt"], row["net_borrowing"]
                    )
                for k in ("salaries", "pensions", "rail_capital", "rail_power"):
                    self.assertAlmostEqual(row[k], base[i][k])
        self.assertGreater(max(r["arrears"] for r in stress), 0)
        self.assertGreater(max(r["draw_buffer"] for r in stress), 0)
        self.assertLess(self.rows["inclusive"][-1]["service_paid"], base[-1]["service_target"])
        self.assertEqual(self.rows["inclusive"][-1]["service_arrears"], 0)

    def test_task_hours_and_public_walkthrough(self):
        full = self.rows["inclusive"]
        base = self.rows["baseline"]
        for result in [*self.rows.values(), list(annual(self.shock))]:
            for row in result:
                self.assertAlmostEqual(
                    fsum(row[k + "_saved_h"] for k in ("professional", "physical", "care")),
                    row["saved_hours"],
                    delta=max(1e-7, 2 * ulp(row["saved_hours"])),
                )
                self.assertTrue(0 <= row["security"] <= row["affordable"] <= 1)
        self.assertEqual(
            [round(full[1][k + "_saved_h"] / 1e6, 2) for k in ("professional", "physical", "care")],
            [72.45, 86.58, 13.69],
        )
        self.assertEqual(
            [round(full[1]["low_" + k + "_usd"], 2) for k in ("tasks", "protection", "ownership")],
            [-25.69, 19.77, 0.67],
        )
        self.assertEqual(
            sum(y["low"] < a["low"] - 0.005 for y, a in zip(full, base, strict=True)), 5
        )
        self.assertEqual(
            sum(y["low"] > a["low"] + 0.005 for y, a in zip(full, base, strict=True)), 20
        )

    def test_published_comparisons(self):
        for name, expected in (
            ("annual.csv", "3ac90081cf1ca05003743779b214890be219bd05be4fe7ca9991a4b4d0a7f4ce"),
            ("enterprises.csv", "c91effea5d90977434453b505d2a6ccea449f9863c1deaa3db6d76245585fb5a"),
        ):
            self.assertEqual(sha256(artifact("development/" + name)).hexdigest(), expected)
        bundle = json.loads(
            artifact("development/index.html").decode().split('id="data">')[1].split("</script>")[0]
        )["national"]
        self.assertEqual(bundle["spec"], NETWORK)
        with io.StringIO(artifact("development/national.csv").decode()) as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 25 * len(NETWORK["plans"]) * len(NETWORK["futures"]))
        for r in rows:
            series = bundle["scenarios"][r["future"]][r["plan"]]
            y = series["years"][int(r["year"]) - 2027]
            self.assertEqual({k: float(r[k]) for k in y}, y)
            self.assertEqual(len(series["firms"]), 0 if r["plan"] == "baseline" else 175)
