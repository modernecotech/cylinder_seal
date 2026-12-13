"""Exercise only the energy contract boundary, without a second national ledger."""

import json
import unittest

from adaptive import energy

BASE = {
    "year": 2027,
    "ai": 1,
    "chips": 1,
    "software": 1,
    "parts": 1,
    "kwh": 0.12,
    "imports": 1,
    "machinery": 1,
    "dust": 1,
    "heat": 1,
    "quality": 1,
    "domestic": False,
    "foreign": False,
}
POLICY = {"energy": "flexible", "power_m": 950, "hurdle": 1.2, "autonomy": 0.7}
LIMITS = {"cash_m": 1500, "fx_m": 1000, "hours": 60e6, "gwh": 400, "mm3": 90}


def advance(state, route="flexible", *, limits=None, policy=None, **world):
    year = state["year"] + 1 if state["year"] is not None else BASE["year"]
    return energy.step(
        state,
        BASE | {"year": year} | world,
        POLICY | {"energy": route} | (policy or {}),
        LIMITS | (limits or {}),
    )


class Contracts(unittest.TestCase):
    def test_bad_observations_do_not_advance_contracts(self):
        state = energy.opening()
        for bad in (
            {"parts": 1.1},
            {"domestic": "false"},
            {"heat": float("nan")},
            {"limits": {"mm3": -1}},
        ):
            with self.assertRaises(ValueError):
                advance(state, **bad)
        self.assertEqual(state, energy.opening())

    def test_local_offer_and_cost_gate(self):
        waiting = advance(energy.opening(), "firm", foreign=True)
        self.assertEqual(waiting["capital_m"], 0)
        fallback = advance(energy.opening(), foreign=True)
        self.assertIn("Start grid", fallback["decisions"])
        local = advance(energy.opening(), domestic=True)
        self.assertIn("Start firm", local["decisions"])
        self.assertLess(local["firm_usd_kwh"], local["grid_usd_kwh"])
        weak = advance(energy.opening(), domestic=True, quality=0.45)
        self.assertIn("Start grid", weak["decisions"])
        strict = advance(energy.opening(), domestic=True, policy={"energy_hurdle": 2})
        self.assertEqual(strict["capital_m"], 0)
        self.assertEqual(
            advance(energy.opening(), "none", domestic=True)["capital_m"], 0
        )

    def test_build_pauses_and_cannot_produce_early(self):
        state = energy.opening()
        start = advance(state, "firm", domestic=True)
        self.assertGreater(start["finish_m"], 0)
        stopped = advance(state, "firm", domestic=False)
        self.assertEqual(stopped["paused_m"], start["capital_m"])
        self.assertEqual(stopped["supply_gwh"], 0)
        partial = advance(state, "none", domestic=True, limits={"cash_m": 1})
        self.assertAlmostEqual(partial["capital_m"], 1)
        for _ in range(3):
            result = advance(state, "none", domestic=True)
            self.assertEqual(result["supply_gwh"], 0)
        self.assertEqual(result["completed_mw"], start["started_mw"])
        live = advance(state, "none", domestic=True)
        self.assertEqual(live["firm_mw"], start["started_mw"])
        self.assertGreater(live["supply_gwh"], 0)
        self.assertGreater(live["fuel_m"], 0)
        self.assertGreater(live["future_upkeep_m"], live["next_upkeep_m"])
        self.assertGreater(live["reused_mm3"], 0)
        self.assertGreater(live["treatment_gwh"], 0)

    def test_shortages_change_output(self):
        state = energy.opening()
        for _ in range(4):
            advance(state, "firm", domestic=True)
        for shortage in ({"cash_m": 0}, {"mm3": 0}, {"hours": 0}, {"fx_m": 0}):
            result = advance(state, "none", domestic=True, limits=shortage)
            self.assertEqual(result["supply_gwh"], 0)
            self.assertGreater(result["deferred_m"], 0)
        self.assertEqual(advance(state, domestic=True, parts=0)["supply_gwh"], 0)
        self.assertEqual(advance(state, domestic=False)["firm_gwh"], 0)
        self.assertGreater(advance(state, domestic=True)["firm_gwh"], 0)

    def test_storage_retires_even_after_outage(self):
        state = energy.opening()
        advance(state, "grid")
        complete = advance(state, "none")
        self.assertEqual(complete["supply_gwh"], 0)
        first = advance(state, "none")
        self.assertGreater(first["charge_gwh"], first["discharge_gwh"])
        self.assertGreater(first["discharge_gwh"], 0)
        self.assertLess(
            advance(state, "none", dust=1.8)["supply_gwh"], first["supply_gwh"]
        )
        for _ in range(13):
            advance(state, "none", parts=0)
        retired = advance(state, "none")
        self.assertAlmostEqual(retired["retired_m"], complete["closure_m"])
        for k in ("renewal_m", "closure_m", "supply_gwh", "next_upkeep_m"):
            self.assertEqual(retired[k], 0)

    def test_accounts_and_hard_limits(self):
        state = energy.opening()
        close = 0
        for i in range(42):
            limits = {"hours": 3e6, "gwh": 18, "mm3": 5, "cash_m": 820, "fx_m": 260}
            row = advance(
                state, limits=limits, domestic=i > 3, parts=0.6 if i % 6 == 0 else 1
            )
            json.dumps(row, allow_nan=False)
            gross = row["capital_m"] + row["upkeep_m"]
            self.assertLessEqual(gross, limits["cash_m"] + 1e-6)
            self.assertLessEqual(row["input_m"], limits["fx_m"] + 1e-6)
            self.assertGreaterEqual(
                gross + 1e-6, row["input_m"] + 4.35 * row["hours"] / 1e6
            )
            for field in ("hours", "gwh", "mm3"):
                self.assertLessEqual(row[field], limits[field] + 1e-6)
            close += row["closure_paid_m"] - row["retired_m"]
            self.assertAlmostEqual(close, row["closure_m"])
            self.assertAlmostEqual(row["firm_gwh"] + row["grid_gwh"], row["supply_gwh"])
            self.assertAlmostEqual(
                row["gross_gwh"],
                row["internal_gwh"]
                + row["line_loss_gwh"]
                + row["supply_gwh"]
                + row["storage_loss_gwh"]
                + row["curtailed_gwh"],
            )
            self.assertAlmostEqual(
                row["mm3"],
                row["build_mm3"]
                + row["consumed_mm3"]
                + row["reused_mm3"]
                + row["discharge_mm3"],
            )
