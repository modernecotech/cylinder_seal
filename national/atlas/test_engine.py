"""Reconstruct programme accounts and challenge service delivery under shortages."""

import unittest

try:
    import numpy as np
except ModuleNotFoundError:
    np = None
else:
    from atlas import engine, physical, project
    from atlas.design import instruction
    from atlas.register import DEFAULT, IDS, OPTIONS, PLANS, configure, register


@unittest.skipIf(np is None, "NumPy required for atlas simulation")
class Programme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.places = register()
        cls.back = engine.backdrop("central")
        cls.names = list(PLANS)
        cls.result, cls.trace, cls.designs = engine.run(
            cls.back, cls.names, places=cls.places, detail=True
        )

    def simulation(self, ids, **changes):
        return engine.run(
            self.back,
            ids,
            {"first": 2028, "second": 2030, "end": 2033} | changes,
            places=self.places,
            detail=True,
        )

    def isolated(self, option, **changes):
        # Schedule a single contract so another service cannot absorb freed resources.
        terms = {
            "starts": {option: 2027},
            "priorities": dict.fromkeys(IDS, 0) | {option: 1},
            "budget_m": 50,
            "term": 2,
        }
        return self.simulation(["combined"], **(terms | changes))

    def test_contract_positions_and_delivery_order(self):
        # Formulae for cold storage, training, etc. index the arrays by position.
        positions = (
            project.M,
            project.G,
            project.W,
            project.R,
            project.F,
            project.L,
            project.C,
            project.H,
            project.E,
            project.A,
            project.S,
            project.V,
        )
        self.assertEqual(
            [IDS[j] for j in positions],
            [
                "maintain",
                "grid",
                "water",
                "repair",
                "food",
                "learn",
                "care",
                "heritage",
                "restore",
                "automation",
                "shade",
                "conserve",
            ],
        )
        for index, d in enumerate(self.designs):
            path = PLANS[d["path"]]
            self.assertEqual(list(d["start"]), path)
            for j, key in enumerate(IDS):
                purchases = [
                    h["year"]
                    for h in self.trace
                    if h["purchases"][index, :, j].sum() > 1e-8
                ]
                if key not in path:
                    self.assertFalse(purchases)
                else:
                    self.assertGreaterEqual(min(purchases), d["start"][key])
        self.assertEqual(self.result["spend_m"][self.names.index("hold")], 0)
        self.assertEqual(self.result["borrowing_m"][self.names.index("hold")], 0)

    def test_annual_budget_debt_service_and_present_cost(self):
        debt = 0
        discounted = np.zeros(len(self.names))
        for i, h in enumerate(self.trace):
            a, n = h["annual"], h["national"]
            self.assertGreaterEqual(h["unused_m"].min(), -1e-7)
            self.assertLessEqual(
                h["allocation_m"].max(), h["backdrop"]["capital_space"] + 1e-7
            )
            np.testing.assert_allclose(
                a["spend_m"],
                a["acquired_m"] + a["deposits_m"] + a["upkeep_m"] + a["debt_service_m"],
                atol=1e-7,
            )
            np.testing.assert_allclose(
                a["spend_m"].sum(1) + h["unused_m"][:, 0],
                h["allocation_m"][:, 0] + h["grant_m"][:, 0] + a["borrowing_m"].sum(1),
                atol=1e-7,
            )
            np.testing.assert_allclose(
                a["interest_m"], debt * DEFAULT["interest"], atol=1e-7
            )
            debt = debt + a["interest_m"] + a["borrowing_m"] - a["debt_service_m"]
            np.testing.assert_allclose(h["local"]["debt_m"], debt, atol=1e-7)
            np.testing.assert_allclose(
                n["inherited_debt_m"], debt.sum(1) + h["backdrop"]["debt_m"], atol=1e-7
            )
            # Repaying principal does not buy another asset.
            discounted += (a["spend_m"] - a["debt_service_m"]).sum(1) / 1.03**i
        np.testing.assert_allclose(self.result["pv_0.03_m"], discounted)
        np.testing.assert_allclose(self.result["tail_0_m"], self.result["renewal_m"])

    def test_nonpayment_constrains_services_and_recovery(self):
        _, h, _ = self.isolated("automation", budget_path={"2028": 0, "2030": 100})
        first = h[0]["annual"]["borrowing_m"]
        self.assertGreater(first.sum(), 0)
        for frozen in h[1:3]:
            self.assertEqual(frozen["operating"].sum(), 0)
            self.assertEqual(frozen["annual"]["borrowing_m"].sum(), 0)
            self.assertGreater(frozen["annual"]["deferred_m"].sum(), 0)
            self.assertGreater(frozen["national"]["overdue_m"][0], 0)
        # Once the principal matures it is in arrears already, never charged twice.
        np.testing.assert_allclose(h[2]["local"]["overdue_m"], h[2]["local"]["debt_m"])
        self.assertGreater(h[3]["annual"]["debt_service_m"].sum(), first.sum())
        self.assertAlmostEqual(h[3]["national"]["overdue_m"][0], 0)
        self.assertGreater(h[3]["national"]["active_seats"][0], 0)

    def test_grant_with_no_credit_creates_no_debt(self):
        n, _, _ = self.isolated("automation", budget_m=0, grant_m=50, national_line_m=0)
        self.assertGreater(n["active_seats"][0], 0)
        self.assertEqual(n["debt_m"][0], 0)
        self.assertEqual(n["borrowing_m"][0], 0)
        self.assertEqual(n["debt_service_m"][0], 0)

    def test_commissioning_and_expiry(self):
        stock = np.zeros_like(self.trace[0]["installed"])
        self.assertGreater(self.result["retired_t"].max(), 0)
        for i, h in enumerate(self.trace):
            for j, option in enumerate(OPTIONS):
                bought = i - option["life"] - 1
                expired = self.trace[bought]["purchases"][:, :, j] if bought >= 0 else 0
                np.testing.assert_allclose(h["retired"][:, :, j], expired)
            stock -= h["retired"]
            self.assertTrue(np.all(h["operating"] <= stock + 1e-7))
            stock += h["purchases"]
            np.testing.assert_allclose(h["installed"], stock, atol=1e-7)
        self.assertGreater(self.trace[0]["purchases"].sum(), 0)
        self.assertEqual(self.trace[0]["operating"].sum(), 0)
        self.assertEqual(self.trace[0]["annual"]["upkeep_m"].sum(), 0)

    def test_retirement_receives_its_original_deposit(self):
        _, trace, _ = self.isolated(
            "automation", technologies={"automation": {"life": 2}}, decommission=0.12
        )
        fund = 0
        for i, h in enumerate(trace):
            a = h["annual"]
            np.testing.assert_allclose(
                a["deposits_m"], 0.12 * a["acquired_m"], atol=1e-7
            )
            original = trace[i - 3]["annual"]["deposits_m"] if i >= 3 else 0
            np.testing.assert_allclose(a["retirement_paid_m"], original, atol=1e-7)
            fund = fund + a["deposits_m"] - original
            np.testing.assert_allclose(
                h["local"]["decommission_fund_m"], fund, atol=1e-7
            )

    def test_renewal_material_balance_and_import_ceiling(self):
        fraction = DEFAULT["recovery"] * DEFAULT["grade"] * DEFAULT["process_yield"]
        self.assertGreater(self.result["reused_t"].max(), 0)
        for h in self.trace:
            a = h["annual"]
            self.assertGreaterEqual(a["disposed_t"].min(), -1e-7)
            np.testing.assert_allclose(
                a["retired_t"], a["released_t"] + a["disposed_t"], atol=1e-7
            )
            np.testing.assert_allclose(
                a["released_t"] + a["net_transfer_t"], a["reused_t"], atol=1e-7
            )
            np.testing.assert_allclose(a["net_transfer_t"].sum(1), 0, atol=1e-7)
            retire = a["retired_t"].sum(1)
            reused = a["reused_t"].sum(1)
            np.testing.assert_allclose(
                retire, reused + a["disposed_t"].sum(1), atol=1e-7
            )
            self.assertTrue(np.all(reused <= retire * fraction + 1e-7))
            self.assertTrue(
                np.all(
                    a["materials_t"].sum(1) - reused <= DEFAULT["materials_t"] + 1e-6
                )
            )
            self.assertLessEqual(
                a["imports_m"].sum(1).max(), DEFAULT["imports_m"] + 1e-6
            )
        no_grade, _, _ = self.simulation(
            ["combined"], grade=0, technologies={"maintain": {"life": 1}}
        )
        self.assertGreater(no_grade["retired_t"][0], 0)
        self.assertEqual(no_grade["reused_t"][0], 0)

    def test_national_rollups_and_work_income(self):
        heads = np.array([p["residents"] for p in self.places])
        sites = heads * DEFAULT["site_ha_per_person"] + np.array(
            [70000 if p["wetland"] else 0 for p in self.places]
        )
        ownership = np.array([d["shared"] for d in self.designs])[:, None]
        floor = 100
        for h in self.trace:
            a, local, n = h["annual"], h["local"], h["national"]
            self.assertTrue(np.all(h["use_h"] <= h["labour_h"] + 1e-5))
            wages = h["use_h"] * 4 / 1e6
            self.assertTrue(np.all(wages <= a["acquired_m"] + a["upkeep_m"] + 1e-7))
            np.testing.assert_allclose(
                local["income_m"], wages + ownership * local["grain_value_m"], atol=1e-7
            )
            for k in ("income_m", "spend_m", "water_mm3", "food_t", "time_h", "debt_m"):
                np.testing.assert_allclose(n[k], local[k].sum(1))
            for k in ("access_pct", "culture_pct", "habitat_pct"):
                weights = sites if k == "habitat_pct" else heads
                np.testing.assert_allclose(
                    n[k], np.average(local[k], axis=1, weights=weights)
                )
            floor = np.minimum(floor, local["access_pct"].min(1))
            np.testing.assert_allclose(n["floor_pct"], floor)

    def test_basin_allocation_and_downstream_returns(self):
        # Full demand in both upstream pools. Only the non-consumed water can flow on.
        requests = np.array([[80.0, 80.0, 95.0, 100.0]])
        reuse = np.array([[0.0, 0.0, 0.0, 4.0]])
        basins = np.array(["tigris", "tigris", "euphrates", "south"])
        fresh, recycled, out = physical.flow(requests, reuse, 100.0, basins, 0.2)
        np.testing.assert_allclose(
            fresh, [[21.6, 21.6, 26.4, 10.4 + 0.28 * (43.2 + 26.4)]]
        )
        np.testing.assert_allclose(recycled, reuse)
        np.testing.assert_allclose(0.72 * fresh.sum() + out, 100.0)
        self.assertGreaterEqual(out.item(), 20.0)
        protected, _, out = physical.flow(requests, reuse, 100.0, basins, 1.0)
        self.assertEqual(protected.sum(), 0)
        self.assertEqual(out.item(), 100)

    def test_annual_water_and_energy_envelopes(self):
        for i, h in enumerate(self.trace):
            a, b = h["annual"], h["backdrop"]
            fresh = DEFAULT["water_mm3"] * min(b["wet"], b["inflow"])
            terminal = h["national"]["terminal_flow_mm3"]
            np.testing.assert_allclose(
                0.72 * a["water_mm3"].sum(1) + terminal, fresh, atol=1e-7
            )
            self.assertGreaterEqual(terminal.min(), fresh * DEFAULT["reserve"] - 1e-7)
            self.assertLessEqual(
                a["reused_mm3"].sum(1).max(), DEFAULT["effluent_mm3"] + 1e-7
            )
            if i:
                installed = self.trace[i - 1]["operating"][:, :, project.W]
                self.assertTrue(
                    np.all(
                        a["reused_mm3"]
                        <= installed * OPTIONS[project.W]["saved_mm3"] + 1e-7
                    )
                )
            if i < 2:
                self.assertEqual(a["reused_mm3"].sum(), 0)
            ceiling = DEFAULT["annual_energy_gwh"] * b["reliability"] + a[
                "generation_gwh"
            ].sum(1)
            self.assertTrue(np.all(a["power_gwh"].sum(1) <= ceiling + 1e-6))
        self.assertGreater(self.result["reused_mm3"].max(), 0)

    def test_shortages_prevent_unfunded_or_unpowered_service(self):
        base, _, _ = self.isolated("automation")
        self.assertGreater(base["active_seats"][0], 0)
        for key in (
            "budget_m",
            "imports_m",
            "materials_t",
            "skill_offer",
            "participation",
            "annual_energy_gwh",
            "water_mm3",
        ):
            with self.subTest(resource=key):
                n, _, _ = self.isolated("automation", **{key: 0})
                self.assertAlmostEqual(n["active_seats"][0], 0)
                if key not in ("annual_energy_gwh", "water_mm3"):
                    self.assertEqual(n["acquired_m"][0], 0)

    def test_grid_generation_needs_water_and_reuse_needs_feedstock(self):
        grid, _, _ = self.isolated("grid")
        dry, _, _ = self.isolated("grid", water_mm3=0)
        self.assertGreater(grid["generation_gwh"][0], 0)
        self.assertEqual(dry["generation_gwh"][0], 0)
        water, _, _ = self.isolated("water")
        limited, _, _ = self.isolated("water", effluent_mm3=0)
        self.assertGreater(water["reused_mm3"][0], 0)
        self.assertEqual(limited["reused_mm3"][0], 0)
        self.assertGreater(limited["water_mm3"][0], water["water_mm3"][0])

    def test_worker_share_moves_earnings_without_creating_more_food(self):
        no_share, _, _ = self.isolated("food", ownership=0)
        all_share, _, _ = self.isolated("food", ownership=1)
        self.assertGreater(all_share["food_t"][0], 0)
        for key in ("spend_m", "food_t", "grain_value_m"):
            np.testing.assert_allclose(all_share[key], no_share[key])
        np.testing.assert_allclose(
            all_share["income_m"] - no_share["income_m"], all_share["grain_value_m"]
        )

    def test_batch_order_and_detail_do_not_change_results(self):
        names = ["industry", "combined", "mixed-000"]
        batch, _, _ = self.simulation(names)
        for i, key in enumerate(names):
            single, history, _ = engine.run(
                self.back,
                [key],
                {"first": 2028, "second": 2030, "end": 2033},
                places=self.places,
            )
            self.assertFalse(history)
            for metric in (
                "spend_m",
                "debt_m",
                "power_gwh",
                "food_t",
                "access_pct",
                "income_m",
            ):
                self.assertAlmostEqual(single[metric][0], batch[metric][i], delta=1e-6)

    def test_combined_stress_propagates_into_finance_and_services(self):
        stress = engine.backdrop("compound")
        n, h, _ = engine.run(stress, ["combined"], places=self.places, detail=True)
        index = self.names.index("combined")
        self.assertLess(
            sum(x["allocation_m"].item() for x in h),
            sum(x["allocation_m"][index, 0] for x in self.trace),
        )
        for key in ("harvest_t", "spend_m", "active_seats", "food_t"):
            self.assertLess(n[key][0], self.result[key][index], key)
        self.assertGreater(n["gap_m"][0], self.result["gap_m"][index])

    def test_place_and_opening_date_change_actual_delivery(self):
        selected = "Nineveh"
        weights = {p["id"]: int(p["id"] == selected) for p in self.places}
        j = next(i for i, p in enumerate(self.places) if p["id"] == selected)
        _, h, _ = self.isolated("food", location=weights, starts={"food": 2030})
        for x in h[:3]:
            self.assertEqual(x["purchases"].sum(), 0)
        self.assertGreater(h[3]["purchases"][0, j, project.F], 0)
        self.assertEqual(h[3]["local"]["food_t"].sum(), 0)
        self.assertGreater(h[4]["local"]["food_t"][0, j], 0)
        self.assertEqual(np.count_nonzero(h[4]["local"]["food_t"]), 1)

    def test_reject_invalid_controls(self):
        for changes in (
            {"loan_share": 1.1},
            {"water_mm3": -1},
            {"budget_m": float("nan")},
            {"grade": True},
            {"term": 0},
            {"discount": [-1]},
            {"starts": {"care": 2052}},
            {"budget_path": {"2025": 7}},
            {"location": {"Atlantis": 2}},
            {"technologies": {"grid": {"life": 1.5}}},
            {"priorities": {"solar": 2}},
            {"technologies": {"automation": {"import_pct": 102}}},
            {"second": 2028},
            {"technologies": {"repair": {"unrecognised": 0}}},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                configure(changes)
        with self.assertRaises(ValueError):
            instruction("unknown design")
