"""Paired behaviour and payment tests for upkeep and emergency renewals."""

import csv
import tempfile
import unittest
from collections import Counter
from math import fsum
from pathlib import Path

import continuity
from inputs.transition import check_operator
from model import Data
from renewal.batch import conditions
from upkeep import DESIGN, ROOT, run
from upkeep.analyse import flags, read
from upkeep.batch import evaluate
from upkeep.case import export


class Upkeep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Data()
        cls.settings = dict(conditions())
        cls.dry = {
            mode: run(cls.d, cls.settings[530], "Maintenance", 130, mode)
            for mode in ("standard", "combined", "reserve", "renew_only", "crews_only")
        }

    def test_no_expansion_during_hold(self):
        for mode, x in self.dry.items():
            annual = {r["year"]: r for r in x["annual"]}
            allowed = mode in ("combined", "reserve", "renew_only")
            for y in (2039, 2040, 2041):
                self.assertLess(annual[y - 1]["access"], 0.5)
                self.assertAlmostEqual(annual[y]["committed"], 0)
                self.assertAlmostEqual(annual[y]["renewal"], 234 if allowed else 0)
                self.assertAlmostEqual(annual[y]["lapsed"], 0 if allowed else 234)
                self.assertLessEqual(annual[y]["renewal"], annual[y - 1]["fund"])
            self.assertGreater(annual[2042]["committed"], 0)

    def test_release_is_narrow(self):
        p = self.d.p | {"continuity": {"release": True, "essential": ["repair"]}}
        s = {
            "access": 0.49,
            "wage_cover": 1,
            "on_time": 1,
            "supplier": 1,
            "arrears": 0,
            "external_gap": 0,
        }
        c = {"funded": True, "renewal_first": True, "oil": 1, "remittance": 1}
        self.assertTrue(continuity.release(p, s, c, "repair", 1))
        for change in (
            {"wage_cover": 0.7},
            {"access": 0.50},
            {"arrears": 1},
            {"external_gap": 1},
            {"on_time": 0.9},
            {"supplier": 0.8},
        ):
            self.assertFalse(continuity.release(p, s | change, c, "repair", 1))
        for change in ({"oil": 0.8}, {"remittance": 0.9}, {"funded": False}, {"renewal_first": False}):
            self.assertFalse(continuity.release(p, s, c | change, "repair", 1))
        self.assertFalse(continuity.release(p, s, c, "tourism", 1))
        self.assertFalse(continuity.release(p, s, c, "repair", 0))

    def test_crews_compete_with_construction(self):
        a, b = self.dry["combined"], self.dry["reserve"]
        late = [r for r in a["firms"] if r["deferred_upkeep"] > 1e-6]
        self.assertEqual([r["year"] for r in late], [2048, 2049, 2050, 2051])
        self.assertTrue(all(r["visit_limit"] == "technicians" for r in late))
        self.assertAlmostEqual(sum(r["deferred_upkeep"] for r in b["firms"]), 0)
        self.assertLess(
            sum(r["committed"] for r in b["annual"]), sum(r["committed"] for r in a["annual"])
        )
        self.assertNotIn("continuity", self.d.p)

    def test_material_cash_and_meter(self):
        normal = self.dry["standard"]
        serviced = self.dry["crews_only"]
        first = serviced["firms"][0]
        self.assertGreater(first["visit_work"], 0)
        # Better condition takes effect only after a completed visit.
        self.assertEqual(first["delivered"], normal["firms"][0]["delivered"])
        for k in ("process", "fee", "charge"):
            self.assertEqual(first[k], normal["firms"][0][k])
        power = fsum(m["visit_gwh"] for m in serviced["monthly"])
        self.assertAlmostEqual(power, fsum(r["visit_power"] for r in serviced["firms"]))
        for row in serviced["monthly"]:
            self.assertGreaterEqual(row["curtailed_gwh"], -1e-7)
            self.assertLessEqual(
                row["charge_gwh"] + row["visit_gwh"], self.d.t["offpeak_gwh_y"] / 12 + 1e-7
            )
        for key in ("inputs_t", "residual_waste_t"):
            self.assertAlmostEqual(
                sum(
                    a[key] - b[key]
                    for a, b in zip(serviced["monthly"][:12], normal["monthly"][:12], strict=True)
                ),
                first["visit_parts"],
            )
        cash = Counter()
        for t in serviced["transactions"]:
            cash[t["year"], t["item"]] += t["usd_m"]
        for r in serviced["firms"]:
            check_operator(r)
            self.assertAlmostEqual(r["contract"], cash[r["year"], "paid service contracts"])
            self.assertAlmostEqual(
                r["cash_cost"],
                sum(r[k] for k in ("wages", "utility", "commission", "upkeep", "credit_service")),
            )
            self.assertLessEqual(r["visit_cost"] + r["deposit_support"], r["contract"] + 1e-7)

    def test_independent_limits(self):
        data = Data()
        policy = {
            "workers": 3000,
            "rate": DESIGN["rate"],
            "release": True,
            "essential": ["repair"],
            "reserve": 0,
            "deposits_first": False,
        }
        data.p["continuity"] = policy
        continuity.validate(policy, data.industries, 0.045)
        for change in (
            {"workers": -1},
            {"reserve": 3001},
            {"essential": ["ghost"]},
            {"rate": policy["rate"] | {"gwh": 500}},
        ):
            with self.assertRaises(ValueError):
                continuity.validate(policy | change, data.industries, 0.045)
        full = Counter(offpeak=100, free_port=100, free_fx=100, free_technicians=100)
        for shock, ceiling, on_time in [
            ({}, 1.2, 1),
            ({}, 0.6, 1),
            ({}, 0, 1),
            ({}, 1.2, 0.5),
            ({"free_port": 0}, 1.2, 1),
            ({"free_fx": 0}, 1.2, 1),
            ({"offpeak": 0}, 1.2, 1),
            ({"free_technicians": 0}, 1.2, 1),
        ]:
            s = Counter(installed=1, maintenance_due=1, deferred_upkeep=1)
            state = {"on_time": on_time, "damage": Counter(repair=0.2)}
            continuity.visits(
                data, state, {"repair": s}, s.copy(), Counter(dict(full) | shock), ceiling, Counter()
            )
            self.assertAlmostEqual(s["visit_work"], ceiling / 1.2 if not shock and on_time == 1 else 0)
            self.assertEqual(s["delivered"], 0)
        with self.assertRaises(ValueError):
            continuity.meter({"curtailed_gwh": 0}, 1)

    def test_priority_switch(self):
        crew = run(self.d, self.settings[0], "Maintenance", 130, "combined")["annual"][-1]
        deposit = run(self.d, self.settings[0], "Maintenance", 130, "deposits_first")["annual"][-1]
        for r in (crew, deposit):
            self.assertAlmostEqual(r["contract"], 480)
        self.assertAlmostEqual(crew["unprovided"], 6.809, places=3)
        self.assertAlmostEqual(crew["maintenance_deferred"], 0)
        self.assertAlmostEqual(deposit["unprovided"], 0)
        self.assertAlmostEqual(1.2 * deposit["maintenance_deferred"], crew["unprovided"])

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "run"
            with self.assertRaises(ValueError):
                export(dest, -1, "Maintenance", 130, "reserve")
            export(dest, 530, "Maintenance", 130, "reserve")
            for key, n in (("monthly", 300), ("standard", 25), ("annual", 25), ("continuation", 25)):
                with (dest / (key + ".csv")).open() as f:
                    self.assertEqual(len(list(csv.DictReader(f))), n)
            with self.assertRaises(FileExistsError):
                export(dest, 530, "Maintenance", 130, "reserve")

    def test_match_published_cases(self):
        selected = {
            (0, "Storage", 130, "combined"),
            (530, "Maintenance", 130, "reserve"),
            (786, "Mixed", 65, "limited"),
            (274, "Food & water", 65, "renew_only"),
        }
        found = set()
        for r in read(ROOT / "data/runs.csv"):
            key = r["cell"], r["package"], r["limit_m"], r["mode"]
            if key not in selected:
                continue
            found.add(key)
            cell, name, cap, mode = key
            values = self.settings[cell]
            base = run(self.d, values, "Continuation", 0, "standard")["annual"]
            result = evaluate(self.d, (cell, values), name, cap, mode, base)[0]
            self.assertEqual(result, r)
            self.assertFalse(flags(r)["national"])
            if cell == 530:
                self.assertTrue(flags(r)["upkeep_current"])
                self.assertFalse(flags(r)["protected"])
        self.assertEqual(found, selected)

    def test_fee_sensitivity_rebalances_contracts(self):
        with (ROOT / "data/fees.csv").open() as f:
            cases = list(csv.DictReader(f))
        self.assertEqual(len(cases), 12)
        full, discount = cases[1:3]
        self.assertEqual(float(discount["fee_percent"]), 90)
        self.assertAlmostEqual(float(full["discharged_gwh"]), float(discount["discharged_gwh"]))
        self.assertGreater(float(discount["contract_m"]), float(full["contract_m"]))
        self.assertGreater(float(discount["extra_bill_relief_m"]), 0)
        self.assertLess(float(full["extra_bill_relief_m"]), 0)
        self.assertLess(float(discount["extra_job_years"]), float(full["extra_job_years"]))
        self.assertTrue(all(r["protected"] == "1" for r in cases[1:]))

    def test_report_counts(self):
        with (ROOT / "data/summary.csv").open() as f:
            groups = [r for r in csv.DictReader(f) if r["package"] == "All"]
        self.assertEqual(len(groups), 14)
        for k, n in {
            "runs": 16128,
            "paid": 1510,
            "upkeep_current": 713,
            "protected": 507,
            "shared": 168,
            "national": 0,
            "household_gap": 16128,
        }.items():
            self.assertEqual(sum(int(r[k]) for r in groups), n)
        with (ROOT / "data/stress.csv").open() as f:
            for r in csv.DictReader(f):
                if int(r["protected"]):
                    self.assertEqual(
                        (float(r["oil"]), float(r["bank_inflow_m"]), float(r["inflow"])), (1, 1800, 1)
                    )
