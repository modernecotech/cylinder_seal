"""The annual plan must spend the same money exactly once."""

from math import fsum
from unittest import TestCase

from iraq.life import shared_terms, replay
from iraq.life.domestic import NETWORK_WORKS
from iraq.life.settlement import Policy
from iraq.planning import (
    RATE,
    YEARS,
    build,
    by_year,
    export_register,
    launch_orders,
    money,
    records,
    service_register,
)
from iraq.planning.projects import FACTORIES, NETWORKS, capital_register, project_register, service_accounts


class AnnualProgramme(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data = replay(**shared_terms())
        cls.national = {r["year"]: r for r in cls.run_data["national"]}
        cls.annual, cls.lines, cls.lots = build(cls.run_data)

    def test_budget_matches_yearly_and_monthly_invoices(self):
        self.assertEqual([r["year"] for r in self.annual], list(YEARS))
        rows = by_year(self.lines)
        fx = by_year(self.run_data["programme_foreign_account"])
        local = by_year(self.run_data["programme_domestic_account"])
        for year in YEARS:
            with self.subTest(year=year):
                for account, key, dom in [
                    ("Capital", "capital_imports_m", "local_investment_real_iqd_m"),
                    ("Public services", "service_imports_m", "local_public_real_iqd_m"),
                ]:
                    entries = [r for r in rows[year] if r["account"] == account]
                    self.assertAlmostEqual(
                        fsum(r["fx_usd_m"] for r in entries), fsum(m[key] for m in fx[year])
                    )
                    self.assertAlmostEqual(
                        fsum(r["local_iqd_bn"] for r in entries),
                        fsum(m[dom] for m in local[year]) / 1000,
                    )
                self.assertAlmostEqual(
                    fsum(r["loan_usd_m"] for r in rows[year]),
                    fsum(m["bridge_draw_m"] for m in fx[year]),
                )

    def test_capital_components_reconcile_with_paid_invoices(self):
        years = by_year(capital_register(self.annual, self.lines))
        invoices = by_year(r for r in self.lines if r["account"] == "Capital")
        for year in YEARS:
            with self.subTest(year=year):
                rows = years[year]
                self.assertEqual(len(rows), len({r["component"] for r in rows}))
                for row in rows:
                    self.assertAlmostEqual(
                        row["cost_usd_bn"], row["local_iqd_tn"] * 1000 / RATE + row["fx_usd_bn"]
                    )
                    self.assertLessEqual(row["loan_usd_bn"], row["fx_usd_bn"])
                self.assertAlmostEqual(
                    fsum(r["cost_usd_bn"] for r in rows),
                    fsum(r["cost_usd_m"] for r in invoices[year]) / 1000,
                )
                self.assertAlmostEqual(
                    fsum(r["cost_usd_bn"] for r in rows if r["purpose"] == FACTORIES),
                    fsum(r["cost_usd_m"] for r in invoices[year] if r["group"] in
                         ("Launch factories", "Factory upgrades", "Supplier tooling")) / 1000,
                )

    def test_prior_rule_and_current_rule_account_for_different_orders(self):
        from iraq.life.publish import OPTIONS, TESTS

        prior = replay(changes=TESTS["residualWorks"][1], **OPTIONS["residualWorks"])
        terms = shared_terms()
        terms["policy"].pop("civil_hours_per_m")
        terms["policy"].pop("utility_bids")
        self.assertEqual(prior["national"], replay(**terms)["national"])
        old_annual, old_lines, _ = build(prior)
        proposals = project_register(old_lines)
        self.assertEqual(
            fsum(r["cost_usd_m"] for r in proposals if r["sector"] == "Works" and r["year"] == 2041),
            0,
        )
        networks = {
            (r["year"], r["component"]): r["cost_usd_bn"]
            for r in capital_register(old_annual, old_lines) if r["purpose"] == NETWORKS
        }
        self.assertGreater(networks[2041, "Generation and grid stages"], 0)
        self.assertEqual(networks[2028, "Streets and local roads"], 0)
        self.assertEqual(networks[2028, "Intercity and freight rail"], 0)
        solar = next(r for r in proposals if r["year"] == 2028 and r["project"] == "Solar")
        self.assertAlmostEqual(networks[2028, "Distributed solar"] * 1000, solar["source_usd_m"])
        self.assertGreater(solar["source_usd_m"], solar["cost_usd_m"])
        for name in ("roads", "rail", "homes"):
            current = next(r for r in self.run_data["construction"]
                           if r["id"] == name and r["year"] == 2028)
            self.assertGreater(current["starts"], 0)
        self.assertLess(self.national[2027]["grid_capital_bn"], prior["national"][1]["grid_capital_bn"])

    def test_paid_network_jobs_use_available_hours_and_open_once(self):
        from iraq.audit import verify_allocation
        from iraq.life.catalogue import settings

        terms = shared_terms()
        p = settings(changes=terms["changes"])
        annual = {r["year"]: r for r in self.run_data["programme_annual"]}
        assets = [r for r in self.run_data["construction"] if r["id"] in NETWORK_WORKS]
        for year in YEARS:
            row = self.national[year]
            current = [r for r in assets if r["year"] == year]
            self.assertAlmostEqual(fsum(r["investment_bn"] for r in current), row["network_paid_bn"])
            self.assertLessEqual(row["task_setup_h"] + row["network_site_h"],
                                 row["task_build_pool_h"] + 1e-5)
            self.assertGreaterEqual(row["grid_capital_bn"] + 1e-7, row["grid_prior_bn"])
            for asset in current:
                due = fsum(r["starts"] for r in assets
                           if r["id"] == asset["id"] and r["due_year"] == year)
                self.assertAlmostEqual(due, asset["ready"])
            verify_allocation(row, annual[year], p, terms["policy"])
        with self.assertRaises(ValueError):
            verify_allocation(self.national[2028] | dict(network_fill=1), annual[2028], p, terms["policy"])

    def test_physical_shortfalls_and_timing_change_actual_delivery(self):
        terms = shared_terms()
        terms["policy"]["civil_hours_per_m"] *= 2
        scarce = replay(**terms)
        self.assertLess(
            fsum(r["network_paid_bn"] for r in scarce["national"][1:6]),
            fsum(self.national[y]["network_paid_bn"] for y in range(2027, 2032)),
        )
        late = replay(**(shared_terms() | {"changes": shared_terms()["changes"] | {"delay": 2}}))
        rail = {r["year"]: r for r in late["construction"] if r["id"] == "rail"}
        self.assertEqual(rail[2031]["ready"], 0)
        self.assertGreater(rail[2033]["ready"], 0)
        for bad in (0, -1, float("inf"), True):
            with self.assertRaises(ValueError):
                Policy(task_profile="near", civil_hours_per_m=bad)
        with self.assertRaises(ValueError):
            Policy(civil_hours_per_m=20000)

    def test_no_free_construction_when_crews_are_unavailable(self):
        terms = shared_terms()
        terms["policy"]["take_up"] = 0
        result = replay(**terms)
        for y in result["national"][1:]:
            self.assertGreater(y["network_bid_bn"], 0)
            self.assertEqual(y["network_paid_bn"], 0)
            self.assertEqual(y["network_site_h"], 0)
        for asset in result["construction"]:
            if asset["id"] in NETWORK_WORKS:
                self.assertEqual(asset["ready"], 0)

    def test_local_shortage_bids_share_a_fixed_budget(self):
        from engine.strategy import utility_bids
        from iraq import DESIGN
        from model import Data

        base = {"solar": 0.1, "desal": 0.1, "care": 0.8}
        catalogue = Data.independent().industries | {"desal": DESIGN["desal"]}

        def bid(shortage, installed=0):
            return utility_bids(
                base, shortage, 100, catalogue, lambda k: installed, DESIGN["water"]
            )

        self.assertEqual(bid({"solar": 0, "desal": 0}), base)
        self.assertEqual(bid({"solar": 1000}, 5800), base)
        for key in ("solar", "desal"):
            revised = bid({key: 1000})
            self.assertAlmostEqual(fsum(revised.values()), 1)
            self.assertGreater(revised[key], base[key])
            self.assertLess(revised["care"], base["care"])

    def test_pilot_is_within_its_paid_order(self):
        self.assertEqual(len(self.lots), 50)
        for lot in self.lots:
            self.assertAlmostEqual(
                lot["pilot_iqd_bn"] * 1000 / RATE + lot["pilot_fx_usd_m"], lot["pilot_usd_m"]
            )
            self.assertGreaterEqual(lot["fx_usd_m"], lot["pilot_fx_usd_m"])
            self.assertAlmostEqual(
                lot["plant_fx_usd_m"] + lot["controls_fx_usd_m"] + lot["spares_fx_usd_m"],
                lot["fx_usd_m"],
            )
            self.assertEqual(lot["opens"], lot["year"] + 2)
        self.assertAlmostEqual(fsum(p["pilot_usd_m"] for p in self.lots), 435)
        self.assertAlmostEqual(
            fsum(p["deferred_usd_m"] for p in self.lots),
            fsum(self.national[y]["industrial_deferred_bn"] for y in range(2027, 2032)) * 1000,
        )

    def test_proposed_order_change_is_not_new_money(self):
        packages = records("launch.csv")
        packages[0]["2030"] = "6"
        packages[1]["2030"] = "6"
        revised = launch_orders(self.national, packages, shared_terms()["policy"]["industry"])
        self.assertNotEqual(revised[30]["cost_usd_m"], self.lots[30]["cost_usd_m"])
        for key in ["local_iqd_bn", "fx_usd_m", "loan_usd_m", "own_fx_usd_m"]:
            self.assertAlmostEqual(fsum(r[key] for r in revised), fsum(r[key] for r in self.lots))
        self.assertEqual(
            self.annual[3]["resident_issue_nominal_iqd_tn"],
            self.national[2030]["issued_bn"] * RATE / 1000,
        )

    def test_reject_unfunded_allocations(self):
        for key, value in [
            ("2027", "9"),
            ("pilot_usd_m", "9000"),
            ("controls_pct_fx", "99"),
            ("spares_pct_fx", "-2"),
        ]:
            packages = records("launch.csv")
            packages[0][key] = value
            with self.assertRaises(ValueError):
                launch_orders(self.national, packages, shared_terms()["policy"]["industry"])
        with self.assertRaises(ValueError):
            money(20, 10, 11)

    def test_local_machines_still_need_imports(self):
        y = self.annual[-1]
        self.assertAlmostEqual(y["finished_machine_fx_bn"], 0)
        self.assertAlmostEqual(y["machinery_raw_fx_bn"], 0.12 * y["machinery_orders_bn"])
        self.assertAlmostEqual(y["machinery_parts_fx_bn"], 0.05 * y["machinery_orders_bn"])
        self.assertGreater(y["capital_fx_bn"], 0)
        self.assertEqual(y["loan_draw_bn"], 0)

    def test_service_units_and_overseas_receipts(self):
        services = service_register(self.run_data)
        self.assertEqual(len(services), 94 * 24)
        for r in services:
            self.assertAlmostEqual(r["ordered"], r["completed"] + r["waiting"], delta=1e-6)
            if r["completed"]:
                self.assertAlmostEqual(r["local_iqd_bn"], r["iqd_per_unit"] * r["completed"] / 1e9)
                self.assertAlmostEqual(r["fx_usd_m"], r["usd_per_unit"] * r["completed"] / 1e6)
        trade = export_register(self.run_data, self.lines)
        for r in trade:
            self.assertAlmostEqual(
                r["total_input_fx_usd_m"],
                r["raw_fx_usd_m"] + r["parts_fx_usd_m"] + r["other_input_fx_usd_m"],
            )
            self.assertAlmostEqual(
                r["sales_usd_m"] - r["selling_fx_usd_m"] - r["total_input_fx_usd_m"],
                r["retained_fx_usd_m"],
            )

    def test_regional_proposals_share_invoices_and_lags(self):
        rows = project_register(self.lines)
        self.assertEqual(len(rows), len(YEARS) * 18)
        invoices = {(r["year"], r["group"], r["project"]): r for r in self.lines}
        for year, group in by_year(rows).items():
            self.assertEqual(len({(r["group"], r["source"]) for r in group}), 18)
            for r in group:
                with self.subTest(year=year, project=r["project"]):
                    original = invoices.get((year, r["group"], r["source"]))
                    if original is None:
                        self.assertEqual(r["cost_usd_m"], 0)
                        self.assertIsNone(r["quantity"])
                        self.assertIsNone(r["due_year"])
                        continue
                    cost = original["cost_usd_m"]
                    proposal = float(r["share_pct"]) * cost / 100
                    self.assertAlmostEqual(r["cost_usd_m"], proposal)
                    self.assertAlmostEqual(proposal + r["remaining_usd_m"], cost)
                    self.assertGreaterEqual(r["remaining_usd_m"], 0)
                    self.assertEqual(r["loan_usd_m"], 0)
                    for k in ("local_iqd_bn", "fx_usd_m", "quantity"):
                        if original[k] is not None:
                            self.assertAlmostEqual(r[k], original[k] * (proposal / cost))
                    self.assertEqual(r["due_year"], original["due_year"])
        site = {(r["year"], r["project"]): r for r in rows}
        self.assertGreater(site[2029, "Food"]["cost_usd_m"], 90)
        self.assertGreater(site[2028, "Roads"]["cost_usd_m"], 0)
        self.assertEqual(site[2046, "Rail"]["due_year"], 2050)
        self.assertIsNone(site[2050, "Rail"]["due_year"])

    def test_failed_site_releases_its_share_until_a_new_decision(self):
        outcomes = {("Solar", 2028): False, ("Solar", 2030): True}
        sites = {r["year"]: r for r in project_register(self.lines, outcomes=outcomes)
                 if r["project"] == "Solar"}
        for year in (2028, 2029):
            self.assertGreater(sites[year]["released_usd_m"], 0)
            self.assertEqual(sites[year]["cost_usd_m"], 0)
            self.assertEqual(sites[year]["remaining_usd_m"], sites[year]["source_usd_m"])
        self.assertGreater(sites[2030]["cost_usd_m"], 0)
        self.assertEqual(sites[2030]["status"], "Accepted")

    def test_reject_duplicate_missing_and_invalid_regional_sources(self):
        proposals = records("projects.csv")
        with self.assertRaises(ValueError):
            project_register(self.lines, proposals + [proposals[0] | {"project": "Second bid"}])
        for key, value in [
            ("source", "No such invoice"), ("share_pct", "101"),
            ("share_pct", "area"), ("area", ""), ("project", proposals[1]["project"]),
        ]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                project_register(self.lines, [proposals[0] | {key: value}, *proposals[1:]])

    def test_service_exports_exclude_goods_and_keep_costs_separate(self):
        trade = export_register(self.run_data, self.lines)
        totals = service_accounts(self.annual, self.lines, trade, [])
        for r in totals:
            year = r["year"]
            self.assertAlmostEqual(r["contracts_usd_bn"], self.national[year]["contract_cost_bn"])
            self.assertAlmostEqual(
                r["service_sales_usd_bn"], self.national[year]["service_exports_bn"]
            )
            self.assertAlmostEqual(
                r["service_sales_usd_bn"],
                r["service_input_fx_usd_bn"] + r["selling_fx_usd_bn"] + r["retained_fx_usd_bn"],
            )
            self.assertAlmostEqual(
                r["service_export_capital_usd_bn"],
                fsum(
                    t["investment_iqd_bn"] / RATE + t["investment_fx_usd_m"] / 1000
                    for t in trade if t["year"] == year and t["sector"] == "Services"
                ),
            )
        self.assertGreater(totals[1]["service_export_capital_usd_bn"], 0)
        self.assertEqual(totals[1]["service_sales_usd_bn"], 0)
        self.assertGreater(totals[2]["retained_fx_usd_bn"], 0)


class InvestmentTiming(TestCase):
    @classmethod
    def setUpClass(cls):
        from iraq.life import early_terms, investment_schedule

        cls.inputs = early_terms()
        cls.case = replay(**cls.inputs)
        cls.years = cls.case["national"][1:]
        cls.shift = investment_schedule()["launch_transfer"]

    def test_same_launch_budget_and_task_eligibility(self):
        from iraq.life import advance_orders
        from iraq.life.publish import OPTIONS, TESTS

        old = shared_terms()
        policy = self.inputs["policy"]
        self.assertEqual(policy, OPTIONS["frontLoad"]["policy"])
        self.assertEqual(self.inputs["changes"], TESTS["frontLoad"][1])
        self.assertEqual(self.inputs["automation"], old["automation"])
        for field in ("rate", "term", "build_years", "line_bn", "import_share"):
            self.assertEqual(policy["industry"][field], old["policy"]["industry"][field])
        self.assertEqual(policy["industry"]["orders_bn"], [62, 67, 59.5, 33, 28.5])
        self.assertEqual(advance_orders([5, 4, 3, 2, 1], 1), [5, 6, 4, 0, 0])
        for invalid in (-0.1, 1.1, float("nan"), True):
            with self.assertRaises(ValueError):
                advance_orders([1] * 5, invalid)

    def test_reconcile_all_packages_credit_and_openings(self):
        annual, lines, lots = build(self.case, policy=self.inputs["policy"], transfer=self.shift)
        capital = by_year(capital_register(annual, lines))
        for lot in records("launch.csv"):
            rows = [r for r in lots if r["code"] == lot["code"]]
            self.assertEqual(len(rows), 5)
            self.assertAlmostEqual(fsum(r["request_usd_m"] for r in rows),
                                   fsum(float(lot[str(i)]) for i in range(2027, 2032)) * 1000)
        self.assertGreater(self.years[0]["industrial_deferred_bn"], 0)
        self.assertGreater(self.years[0]["bridge_draw_bn"], 0)
        for i, y in enumerate(self.years):
            self.assertAlmostEqual(y["industrial_opened_bn"],
                                   self.years[i-2]["industrial_order_bn"] if i >= 2 else 0)
            self.assertAlmostEqual(fsum(r["cost_usd_bn"] for r in capital[y["year"]]),
                                   y["investment_bn"])
            self.assertLessEqual(y["bridge_draw_bn"], y["industrial_imports_bn"])
        self.assertAlmostEqual(fsum(y["bridge_draw_bn"] for y in self.years),
                               fsum(y["bridge_principal_bn"] for y in self.years))
        with self.assertRaises(ValueError):
            build(self.case)

    def test_same_six_year_sum_and_no_early_task_output(self):
        from iraq.audit import verify_allocation
        from iraq.life.catalogue import settings

        months = self.case["programme_monthly"]
        rates = [m["investment_rate"] for m in months[::12]]
        self.assertAlmostEqual(fsum(rates[:6]), 6 * 0.139 + (0.42 - 0.139) * 3.5)
        self.assertGreater(rates[0], 0.139 + (0.42 - 0.139) / 6)
        self.assertLess(rates[5], 0.42)
        self.assertAlmostEqual(rates[6], 0.42)
        self.assertEqual(self.years[0]["task_saved_h"], 0)
        self.assertGreater(self.years[1]["task_saved_h"], 0)
        self.assertGreater(self.years[0]["task_capital_bn"], 0)
        bad = [months[0] | dict(investment_rate=0.42), *months[1:12]]
        with self.assertRaisesRegex(ValueError, "timed investment rate"):
            verify_allocation(self.years[0], self.case["programme_annual"][0],
                              settings(changes=self.inputs["changes"]), self.inputs["policy"], bad)

    def test_goods_bids_share_the_export_account_and_need_buyers(self):
        from iraq.life.catalogue import PRODUCTS

        factories = {p["name"] for p in PRODUCTS if p["factory"]}
        flows = by_year(self.case["trade"])
        for y in self.years:
            trades = flows[y["year"]]
            goods = [r for r in trades if r["product"] in factories]
            self.assertAlmostEqual(fsum(r["investment_bn"] for r in trades), y["export_capital_bn"])
            for r in trades:
                self.assertLessEqual(r["investment_bn"], r["requested_bn"] + 1e-8)
                if r["investment_bn"] > 1e-8:
                    self.assertGreater(r["net_fx_per_capital"], 0)
            if y["year"] <= 2031:
                eligible = fsum(r["requested_bn"] for r in goods)
                self.assertGreaterEqual(fsum(r["investment_bn"] for r in goods) + 1e-7,
                                        min(eligible, 0.25 * y["export_capital_bn"]))
            self.assertLessEqual(fsum(r["sold_bn"] for r in goods), y["factory_limit_bn"] + 1e-7)
        self.assertEqual(self.years[0]["export_capital_bn"], 0)
        self.assertGreater(fsum(r["investment_bn"] for r in flows[2028] if r["product"] in factories), 0)

    def test_priority_expires_only_when_paid_plant_opens(self):
        from iraq.life import early_terms

        terms = early_terms()
        rule = terms["policy"]
        rule["industry"]["orders_bn"][0] = 0
        rule["preopening_priority"] = 0.45
        run = replay(**terms)
        years = run["national"][1:]
        self.assertEqual(years[2]["industrial_opened_bn"], 0)
        self.assertGreater(years[3]["industrial_opened_bn"], 0)
        shares = []
        for year, months in by_year(run["programme_monthly"]).items():
            for m in months:
                free = (m["other_investment_m"] - m["sales_investment_m"]
                        - m["source_extra_capital_m"] + m["partnership_displaced_m"]
                        + m["household_priority_m"] - years[year-2027]["upkeep_bn"] * 1000 / 12)
                if free > 1e-4:
                    shares.append((year, m["household_priority_m"] / free))
        self.assertTrue(any(year == 2029 and share > 0.2 for year, share in shares))
        self.assertTrue(all(share <= 0.2 + 1e-7 for year, share in shares if year >= 2030))

    def test_invalid_capital_parameters(self):
        rule = self.inputs["policy"]
        for field, value in (("advance", 1.1), ("works_years", 1.5), ("through", 2026),
                             ("goods_share", -0.01), ("task_pct", 111), ("export_pct", 101)):
            with self.assertRaises(ValueError):
                Policy(**(rule | {"front_load": rule["front_load"] | {field: value}}))
        with self.assertRaises(ValueError):
            Policy(preopening_priority=0.45)
