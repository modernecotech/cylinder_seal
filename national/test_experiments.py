"""Counterfactuals, numeric interactions and constraints on new services."""

import csv
import json
import tempfile
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

import drivers
from experiments import METRICS, contrasts, custom, experiment, unique, validate
from model import Data, read_json, simulate


class Experiments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Data()

    def run_case(self, package="Trade and reuse", **levels):
        return simulate(
            self.d, package, "Renewal first", paths={k: [[2027, v]] for k, v in levels.items()}
        )

    def test_guardrails(self):
        d = self.d
        for x in [
            None,
            [],
            {"x": [[2027, 1]]},
            {"heat": []},
            {"heat": [[2027]]},
            {"heat": [[2027, 1], [2027, 1.1]]},
            {"heat": [[2040, 1], [2039, 1]]},
            {"heat": [[2052, 1]]},
            {"heat": [[True, 1]]},
            *({"heat": [[2027, v]]} for v in ["1", True, float("inf"), float("nan"), 0, -1]),
        ]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                drivers.schedule(d, x)
        with self.assertRaises(ValueError):
            json.loads('{"oil":1,"oil":0.8}', object_pairs_hook=unique)
        example = read_json("example")
        for patch in [
            {"mixes": {"Bad": {"milk": 1}}},
            {"mixes": {"Cooperative supply": {"dairy": 0.9}}},
            {"axes": {"heat": {"years": [2028, 2029], "levels": [1, 1]}}},
            {"paths": {"qualified_share": [[2027, 0.75]]}},
            {"packages": ["Mixed"]},
            {"scenarios": []},
            {"scenario": "missing"},
        ]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                validate(d, example | patch)

    def test_interpolation_window_and_no_cross_run_leaks(self):
        d = self.d
        config = deepcopy((d.p, d.t, d.industries))
        baseline = simulate(d, "Continuation", "Central")["annual"]
        changed = simulate(
            d,
            "Continuation",
            "Central",
            paths={
                "annual_ceiling_m": [[2028, 500], [2030, 800]],
                "grid_loss": [[2032, 0.18]],
                "port_usd_t": [[2027, 75]],
            },
            windows={"heat": (2029, 2029, 1.25)},
        )["annual"]
        self.assertEqual([r["ceiling"] for r in changed[:5]], [1000, 500, 650, 800, 800])
        for i in (0, 1, 3):
            self.assertEqual(changed[i]["load"], baseline[i]["load"])
        self.assertGreater(changed[2]["load"], baseline[2]["load"])
        self.assertGreater(changed[5]["reliability"], baseline[5]["reliability"])
        self.assertEqual(config, (d.p, d.t, d.industries))
        self.assertEqual(baseline, simulate(d, "Continuation", "Central")["annual"])

    def test_known_nonlinear_surface_and_missing_cells(self):
        axes = {"x": {"levels": [0, 1]}, "y": {"levels": [0, 1]}, "z": {"levels": [0, 1, 2]}}
        rows = [
            dict(
                package="p", x=x, y=y, z=z, **dict.fromkeys(METRICS, 3 * x + 2 * y + 4 * x * y + z * z)
            )
            for x, y, z in product(range(2), range(2), range(3))
        ]
        result = {
            (v["driver"], v["interaction_with"]): (v["contract_m"], v["matched_sets"])
            for v in contrasts(rows, axes, ["p"])
        }
        self.assertEqual(
            result,
            {
                ("x", ""): (5, 6),
                ("y", ""): (4, 6),
                ("z", ""): (4, 4),
                ("x", "y"): (4, 3),
                ("x", "z"): (0, 2),
                ("y", "z"): (0, 2),
            },
        )
        for invalid in [rows[:-1], rows + [rows[0]]]:
            with self.assertRaises(ValueError):
                list(contrasts(invalid, axes, ["p"]))

    def test_custom_design_fixed_axes_and_matched_continuation(self):
        spec = read_json("example")
        self.assertEqual(validate(self.d, spec), 18)
        self.assertEqual(validate(self.d, read_json("design")), 320)
        spec["axes"]["qualified_share"]["levels"] = [0.6]
        rows, effects = experiment(self.d, spec)
        self.assertEqual((len(rows), len(effects)), (6, 3))
        self.assertEqual(len({r["authorization_m"] for r in rows}), 1)
        self.assertTrue(all(r["extra_job_years"] == 0 for r in rows if r["package"] == "Continuation"))
        self.assertNotIn("Cooperative supply", self.d.p["packages"])
        self.assertGreater(effects[-1]["additional_participant_years"], 0)
        self.assertEqual(effects[-1]["extra_job_years"], 0)

    def test_funded_services_bounded_by_feed_buyer_and_cash(self):
        r = self.run_case(debris_t=20000, road_buyer_t=5000)
        self.assertGreater(r["annual"][0]["road_base_t"], 0)
        for a in r["annual"]:
            self.assertLessEqual(a["sorted_debris_t"], 20000.00001)
            self.assertLessEqual(a["road_base_t"], 5000.00001)
            self.assertAlmostEqual(a["road_base_t"] + a["rejects_t"], a["sorted_debris_t"])
            self.assertAlmostEqual(a["milk_chilled_t"] * 0.10, a["milk_saved_t"])
        for disabled in ({"qualified_share": 0}, {"road_buyer_t": 0}, {"debris_t": 0}):
            run = self.run_case(**disabled)
            self.assertEqual(sum(a["road_base_t"] for a in run["annual"]), 0)
            self.assertEqual(
                sum(a["capital_m"] for a in run["applications"] if a["id"] == "aggregate"), 0
            )
        central = simulate(self.d, "Trade and reuse", "Central")["annual"]
        self.assertEqual(central[0]["road_base_t"], 0)
        severe = self.run_case(grid_loss=0.95)["annual"][0]
        for k in ("milk_chilled_t", "road_base_t", "freight_handled_t"):
            self.assertEqual(severe[k], 0)

    def test_heat_changes_only_cooling_savings_per_active_unit(self):
        for name, ratio in [("Maintenance", 1), ("Cooling", 1.3)]:

            def intensity(run):
                r = run["firms"][0]
                return r["saving"] / (r["activity"] * r["installed"])

            hot = self.run_case(name, heat=1.3)
            basic = self.run_case(name)
            self.assertAlmostEqual(intensity(hot) / intensity(basic), ratio)
            self.assertGreater(hot["annual"][0]["load"], basic["annual"][0]["load"])
            self.assertAlmostEqual(
                sum(m["avoided_gwh"] for m in hot["monthly"][:12]),
                sum(r["saving"] for r in hot["firms"] if r["year"] == 2027),
            )

    def test_freight_is_lagged_and_care_is_participation(self):
        closed = self.run_case(port_capacity_t=4500, hub_share=0)["annual"]
        active = self.run_case(port_capacity_t=4500)["annual"]
        self.assertEqual(closed[0], active[0])
        self.assertGreater(active[1]["committed"], closed[1]["committed"])
        on = self.run_case("Local livelihoods")["annual"]
        off = self.run_case("Local livelihoods", care_uptake=0)["annual"]
        self.assertGreater(on[0]["paid_care_places"], 0)
        for a, b in zip(on, off, strict=True):
            self.assertAlmostEqual(a["workforce"] - b["workforce"], a["additional_participants"])
            self.assertLessEqual(
                a["additional_participants"], min(a["paid_care_places"], a["working_age"] * 0.0025)
            )
            self.assertEqual(a["employment"], b["employment"])

    def test_cli_replay_and_abort_before_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            source = p / "config.json"
            spec = {
                "scenario": "Central",
                "packages": ["Continuation", "Cooling"],
                "paths": {"oil": [[2027, 0.55]]},
            }
            source.write_text(json.dumps(spec))
            with self.assertRaisesRegex(ValueError, "cell 1.*protected obligations"):
                custom(source, p / "failed")
            self.assertFalse((p / "failed").exists())
            del spec["paths"]
            source.write_text(json.dumps(spec))
            custom(source, p / "a")
            custom(p / "a/experiment.json", p / "b")
            for path in (p / "a").iterdir():
                self.assertEqual(path.read_bytes(), (p / "b" / path.name).read_bytes())
            with (p / "a/annual.csv").open() as file:
                self.assertEqual(len(list(csv.DictReader(file))), 50)
            with self.assertRaisesRegex(ValueError, "empty output"):
                custom(source, p / "a")
