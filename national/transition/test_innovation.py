"""Matched funded trials using the same external quality and procurement policy."""

import unittest
from math import fsum

from adaptive.capability import opening, step
from adaptive.scenarios import path, policy
from transition.innovation import profile

ROOM = {"cash_m": 500, "fx_m": 500, "hours": 25e6, "gwh": 500, "mm3": 20}


def experiment(research, future="normal", *, money=35, limits=ROOM, **external):
    state = opening()
    plan = policy("adaptive", {"research_m": money}) | {"innovation": research}
    return [step(state, w | external, plan, limits) for w in path(future)]


class Research(unittest.TestCase):
    def test_funded_failures_have_product_specific_delayed_benefits(self):
        rows = experiment("learning")
        self.assertEqual(rows, experiment("learning"))
        opening_trial = rows[0]["tests"]["residue_carbon"]
        self.assertEqual(opening_trial["score"], 1.0)
        self.assertFalse(opening_trial["passed"])
        self.assertGreater(rows[0]["knowledge"]["residue_carbon"], 0)
        self.assertEqual(
            rows[1]["tests"]["residue_carbon"]["score"],
            1 + rows[0]["knowledge"]["residue_carbon"],
        )
        self.assertTrue(
            any(
                r["residue_score"] >= 1.025 and r["refinery_score"] < 1.09
                for r in rows
                if r["refinery_score"] is not None and r["residue_score"] is not None
            )
        )
        self.assertGreater(sum(r["cell_orders_mwh"] for r in rows), 0)
        self.assertTrue(any(r["cell_ready"] for r in rows))
        for i, r in enumerate(rows):
            if r["cell_ready"]:
                self.assertGreater(i, 0)
                for k in ("salt", "storage/independent", r["carbon_source"]):
                    self.assertIn(k, rows[i - 1]["qualified"])
                    self.assertTrue(
                        any(
                            x["tests"].get(k, {}).get("passed")
                            for x in rows[max(0, i - 7) : i]
                        )
                    )
            if r["cell_orders_mwh"]:
                self.assertTrue(r["cell_ready"])
                self.assertEqual(r["routes"]["storage"], "independent")
                self.assertAlmostEqual(
                    450 * r["orders"]["storage"], r["cell_orders_mwh"]
                )

    def test_transfer_is_paid_and_access_limited(self):
        domestic = experiment("learning")
        partner = experiment("partner")
        self.assertEqual(partner[0]["tests"]["residue_carbon"]["score"], 1)
        self.assertGreater(
            partner[0]["knowledge"]["residue_carbon"],
            domestic[0]["knowledge"]["residue_carbon"],
        )
        self.assertGreater(sum(r["transfer_m"] for r in partner), 0)
        for row in partner:
            self.assertLessEqual(
                row["transfer_m"], min(row["input_m"], row["research_m"])
            )
            self.assertLessEqual(row["research_m"], 35)
            self.assertAlmostEqual(
                row["research_m"], fsum(t["cost_m"] for t in row["tests"].values())
            )
            self.assertAlmostEqual(
                row["failed_m"],
                fsum(t["cost_m"] for t in row["tests"].values() if not t["passed"]),
            )
        self.assertEqual(
            experiment("partner", software=0), experiment("learning", software=0)
        )

    def test_no_capability_from_unfunded_or_unpowered_research(self):
        for key in ROOM:
            rows = experiment("partner", limits=ROOM | {key: 0})
            for r in rows:
                self.assertIsNone(r["salt_score"])
                self.assertEqual(r["trials"], 0)
                self.assertEqual(r["learning_gain"], 0)
                self.assertEqual(r["cell_orders_mwh"], 0)
        self.assertFalse(any(r["cell_ready"] for r in experiment("partner", money=0)))

    def test_stagnation_failure_and_external_breakthrough(self):
        for scenario in [
            "stagnant",
            "failure",
            profile("partner", {"response": {"salt": 0}}),
        ]:
            rows = experiment(scenario)
            self.assertGreater(sum(r["failed_m"] for r in rows), 0)
            self.assertFalse(any(r["cell_ready"] or r["cell_orders_mwh"] for r in rows))
        self.assertTrue(
            any(r["cell_ready"] for r in experiment("stagnant", quality=1.10))
        )
        blocked = experiment(profile("partner", {"response": {"refinery_carbon": 0}}))
        self.assertTrue(
            any(
                r["cell_orders_mwh"] and r["carbon_source"] == "residue_carbon"
                for r in blocked
            )
        )

    def test_qualified_design_can_lose_market_or_feedstock(self):
        cheap = experiment("partner", "cheap")
        self.assertTrue(any(r["cell_ready"] for r in cheap))
        self.assertFalse(any(r["cell_orders_mwh"] for r in cheap))
        blocked = experiment(profile("partner", {"limits": {"salt": 0}}))
        self.assertTrue(
            any(
                r["comparison"]["storage"]["independent"]["reason"] == "feedstock"
                for r in blocked
            )
        )
        self.assertFalse(any(r["cell_orders_mwh"] for r in blocked))

    def test_processing_and_retirement_reconcile(self):
        rows = experiment(profile("partner", {"limits": {"pet": 100, "salt": 12}}))
        self.assertGreater(sum(r["shade_orders_t"] for r in rows), 0)
        self.assertGreater(sum(r["cell_orders_mwh"] for r in rows), 0)
        self.assertGreater(sum(r["recovered_t"] for r in rows), 0)
        installed = {"shade": 0.0, "storage": 0.0}
        for r in rows:
            self.assertLessEqual(r["process_gwh"], r["gwh"] + 1e-8)
            self.assertLessEqual(r["process_mm3"], r["mm3"] + 1e-8)
            self.assertAlmostEqual(r["retired_t"], r["recovered_t"] + r["residual_t"])
            self.assertLessEqual(r["capital_m"] + r["upkeep_m"], ROOM["cash_m"] + 1e-8)
            for k in ("hours", "gwh", "mm3"):
                self.assertLessEqual(r[k], ROOM[k] + 1e-8)
            for name, x in r["production"].items():
                self.assertLessEqual(x["feed"].get("salt", 0), 12.00001)
                self.assertLessEqual(x["feed"].get("pet", 0), 100.00001)
                self.assertAlmostEqual(
                    sum(x["feed"].values()) + x["other_t"],
                    x["product_t"] + x["reject_t"],
                )
                installed[name] += x["product_t"]
            for name, x in r["retirement"].items():
                installed[name] -= x["retired_t"]
                self.assertGreaterEqual(installed[name], -1e-6)

    def test_experience_affects_quotes_and_depreciates(self):
        base = experiment("learning")
        flat = experiment(profile("learning", {"conversion": 0}))
        self.assertGreater(
            sum(r["cell_orders_mwh"] for r in base),
            sum(r["cell_orders_mwh"] for r in flat),
        )
        state = opening()
        plan = policy("adaptive") | {"innovation": "learning"}
        normal = path("normal")
        for w in normal[:7]:
            row = step(state, w, plan, ROOM)
        old = row["knowledge"]
        row = step(state, normal[7], plan, ROOM | {"cash_m": 0})
        for k, v in old.items():
            self.assertAlmostEqual(row["knowledge"][k], v * 0.98)
        self.assertEqual(row["learning_gain"], 0)

    def test_invalid_assumptions_identified(self):
        for p in [
            {"progress": -1},
            {"transfer": True},
            {"conversion": 1.1},
            {"ceiling": float("inf")},
            {"retention": 1.1},
            {"response": {"plastic": 1}},
            {"yields": {"salt": 0}},
            {"extra": 0},
        ]:
            with self.assertRaises(ValueError):
                profile("partner", p)
