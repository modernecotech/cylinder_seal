"""Renewal money follows service. Closing deposits cannot fund a same-year purchase."""

import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from industry import supplement
from model import Data, simulate
from renewal.analyse import read, status
from renewal.batch import ROOT, conditions, evaluate, simulate_policy
from renewal.case import export


class Renewal(unittest.TestCase):
    def test_supplement_only_pays_eligible_shortfalls_pro_rata(self):
        for on_time in [1, 0.8]:
            sectors = {
                k: Counter(
                    unprovided=need, activity=activity, resource_limit=activity, delivered=service
                )
                for k, need, activity, service in [
                    ("a", 4, 0.5, 1),
                    ("b", 8, 1, 1),
                    ("c", 30, 0.49, 1),
                    ("d", 1, 1, 0),
                ]
            }
            state = {"fund": Counter(), "on_time": on_time}
            totals = Counter(contract=10, unprovided=43)
            supplement(state, sectors, totals, 16, 0.5)
            expected = Counter(a=2, b=4) if on_time == 1 else Counter()
            self.assertEqual(state["fund"], expected)
            self.assertEqual(totals["contract"], 10 + sum(expected.values()))
            self.assertEqual(totals["unprovided"], 43 - sum(expected.values()))
            for k, s in sectors.items():
                self.assertEqual(s["deposit_support"], expected[k])
                self.assertEqual(s["renewal_deposit"], s["contract"])
        for floor in [0, True, 1.5]:
            with self.assertRaises(ValueError):
                supplement(state, sectors, totals, 16, floor)

    def test_reference_rollforward_and_no_new_budget(self):
        d = Data()
        values = next(conditions())[1]
        ordinary = simulate_policy(d, values, "Maintenance", 130, "ordinary")
        topped = simulate_policy(d, values, "Maintenance", 130, "half")
        self.assertNotIn("programme_limit_m", d.p)
        self.assertNotIn("deposit_activity_floor", d.p)
        self.assertEqual(ordinary["firms"][0]["delivered"], topped["firms"][0]["delivered"])
        self.assertGreater(topped["firms"][0]["deposit_support"], 0)
        self.assertLess(topped["annual"][0]["legacy"], ordinary["annual"][0]["legacy"])
        balance = 0
        for firm, y in zip(topped["firms"], topped["annual"], strict=True):
            self.assertAlmostEqual(firm["opening_fund"], balance)
            self.assertLessEqual(firm["renewal_paid"], balance + 1e-6)
            balance += firm["renewal_deposit"] - firm["renewal_paid"]
            self.assertAlmostEqual(balance, firm["closing_fund"])
            self.assertLessEqual(y["contract"], 480 + 1e-6)
            self.assertAlmostEqual(
                sum(
                    y[k]
                    for k in ("legacy", "committed", "contract", "training", "overlap", "protection")
                ),
                1000,
            )
        first = next(y for y in topped["annual"] if y["renewal_due"] > 0)
        self.assertEqual(first["year"], 2033)
        self.assertAlmostEqual(first["renewal"], 117)
        self.assertAlmostEqual(first["lapsed"], 0)
        self.assertGreater(first["maintenance_deferred"], 0)
        self.assertGreater(first["household_gap"], 0)

    def test_no_cash_in_disruption_or_without_authorisation(self):
        d = Data()
        d.p["deposit_activity_floor"] = 0.5
        for scenario in ("Central", "Severe power loss"):
            run = simulate(d, "Maintenance", scenario)
            self.assertEqual(sum(s["deposit_support"] for s in run["firms"]), 0)
        run = simulate(d, "Maintenance", "Funded stress")
        arrears = {r["year"] + 1 for r in run["annual"] if r["arrears"] > 1e-6}
        after = [s for s in run["firms"] if s["year"] in arrears]
        self.assertTrue(after)
        self.assertTrue(all(s["contract"] == s["deposit_support"] == 0 for s in after))

    def test_replay_stored_pairs(self):
        data = Data()
        combos = list(conditions())
        cases = [
            (combos[0], "Maintenance", 130, "half"),
            (combos[1], "Mixed", 520, "ordinary"),
            (combos[-1], "Trade and reuse", 260, "three_quarters"),
        ]
        keys = {(s[0], k, c, t) for s, k, c, t in cases}
        actual = {
            (r["cell"], r["package"], r["limit_m"], r["rule"]): r
            for r in read(ROOT / "data/runs.csv")
            if (r["cell"], r["package"], r["limit_m"], r["rule"]) in keys
        }
        for setting, name, cap, rule in cases:
            base = simulate_policy(data, setting[1], "Continuation", 0, "ordinary")["annual"]
            expected, _, _, _ = evaluate(data, setting, name, cap, rule, base)
            row = actual[setting[0], name, cap, rule]
            self.assertEqual({k: ("" if v is None else v) for k, v in expected.items()}, row)
            if not setting[0]:
                self.assertTrue(status(row)["paid"])
                self.assertFalse(status(row)["upkeep_current"])
                self.assertFalse(status(row)["national"])
                self.assertFalse(status(row | {"first_due_m": 0})["paid"])
                self.assertFalse(status(row | {"all_components_years": 24})["paid"])

    def test_case_export_and_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "case"
            for cell, limit in [(0, 0), (0, 521), (-1, 130)]:
                with self.assertRaises(ValueError):
                    export(out, cell, "Maintenance", limit, "half")
            self.assertFalse(out.exists())
            export(out, 0, "Maintenance", 130, "half")
            for name, count in [("annual", 25), ("monthly", 300), ("continuation", 25)]:
                with (out / (name + ".csv")).open() as file:
                    self.assertEqual(len(list(csv.DictReader(file))), count)

    def test_water_access_hold_even_with_renewal_cash(self):
        data = Data()
        settings = dict(conditions())
        self.assertEqual(settings[786] | {"inflow": 0.6}, settings[530])

        def years(cell):
            run = simulate_policy(data, settings[cell], "Maintenance", 130, "half")
            return {r["year"]: r for r in run["annual"]}

        normal = years(786)
        dry = years(530)
        self.assertEqual(sum(y["lapsed"] for y in normal.values()), 0)
        self.assertLess(dry[2038]["access"], data.p["access_floor"])
        self.assertAlmostEqual(dry[2038]["fund"], 819)
        for year in (2039, 2040, 2041):
            self.assertEqual(dry[year]["committed"], 0)
            self.assertAlmostEqual(dry[year]["lapsed"], 234)
        self.assertGreater(dry[2042]["committed"], 0)
        self.assertAlmostEqual(sum(y["lapsed"] for y in dry.values()), 702)
        # Separate diagnostic outside the grid. Loosening the hold changes the
        # replacement count even though access is still below the original floor.
        data.p["access_floor"] = 0.47
        diagnostic = years(530)
        self.assertLess(min(y["access"] for y in diagnostic.values()), 0.50)
        self.assertAlmostEqual(sum(y["lapsed"] for y in diagnostic.values()), 0)

    def test_report_counts_and_denominators(self):
        rows = list(read(ROOT / "data/runs.csv"))
        self.assertTrue(all(r["peak_unmet_household_m"] > 0 for r in rows))
        grid = [r for r in rows if r["cell"] and r["limit_m"]]
        self.assertEqual(len(grid), 13824)
        counts = Counter(k for r in grid for k, v in status(r).items() if v)
        self.assertEqual((counts["first_replaced"], counts["all_replaced"]), (6444, 449))
        self.assertEqual((counts["paid"], counts["gains"], counts["upkeep_current"]), (223, 89, 0))
        paid = [r for r in grid if status(r)["paid"]]
        self.assertEqual({(r["oil"], r["bank_inflow_m"], r["inflow"]) for r in paid}, {(1, 1800, 1)})
        self.assertEqual(len({r["cell"] for r in paid}), 16)
        self.assertEqual(Counter(r["rule"] for r in paid), {"half": 188, "three_quarters": 35})
        ref = [r for r in rows if not r["cell"] and status(r)["paid"]]
        self.assertEqual(Counter(r["limit_m"] for r in ref), {260: 2, 130: 7, 65: 9})
