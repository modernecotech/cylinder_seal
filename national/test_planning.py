"""The annual plan must spend the same money exactly once."""

from math import fsum
from unittest import TestCase

from iraq.life import compare, default_terms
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
from iraq.planning.projects import project_register, service_accounts


class AnnualProgramme(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data = compare()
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
        revised = launch_orders(self.national, packages, default_terms()["policy"]["industry"])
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
                launch_orders(self.national, packages, default_terms()["policy"]["industry"])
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
                    proposal = min(float(r["share_pct"]) * cost / 100, float(r["limit_usd_m"]))
                    self.assertAlmostEqual(r["cost_usd_m"], proposal)
                    self.assertAlmostEqual(proposal + r["remaining_usd_m"], cost)
                    self.assertGreaterEqual(r["remaining_usd_m"], 0)
                    self.assertEqual(r["loan_usd_m"], 0)
                    for k in ("local_iqd_bn", "fx_usd_m", "quantity"):
                        if original[k] is not None:
                            self.assertAlmostEqual(r[k], original[k] * (proposal / cost))
                    self.assertEqual(r["due_year"], original["due_year"])
        site = {(r["year"], r["project"]): r for r in rows}
        self.assertEqual(site[2029, "Food"]["cost_usd_m"], 90)
        self.assertEqual(site[2028, "Roads"]["cost_usd_m"], 0)
        self.assertEqual(site[2050, "Rail"]["due_year"], 2054)

    def test_reject_duplicate_missing_and_invalid_regional_sources(self):
        proposals = records("projects.csv")
        with self.assertRaises(ValueError):
            project_register(self.lines, proposals + [proposals[0] | {"project": "Second bid"}])
        for key, value in [
            ("source", "No such invoice"), ("share_pct", "101"),
            ("limit_usd_m", "-1"), ("area", ""), ("project", proposals[1]["project"]),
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
        self.assertGreater(totals[2]["service_export_capital_usd_bn"], 0)
        self.assertEqual(totals[2]["service_sales_usd_bn"], 0)
        self.assertGreater(totals[3]["retained_fx_usd_bn"], 0)
