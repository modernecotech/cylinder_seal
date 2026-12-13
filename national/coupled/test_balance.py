"""Rebuild the national comparison from the trace, the city plan and local orders."""

import csv
import json
import unittest
from collections import Counter
from math import fsum

from coupled.base import POLICY, ROOT, TERMS, common, settings
from coupled.simulation import simulate


def total(rows, field):
    # Local records omit activities without transactions in that area.
    return fsum(r.get(field, 0) for r in rows)


class NationalAccounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = common("central")
        cls.paths = {
            case: simulate(cls.env, settings(case), trace=True)
            for case in ("reference", "linked", "freeze", "expansion")
        }

    def close(self, actual, expected):
        self.assertAlmostEqual(actual, expected, delta=1e-6)

    def test_reference_preserves_inherited_accounts_and_whole_city(self):
        root = ROOT.parent / "inputs"
        rail = json.loads((root / "rail.json").read_bytes())
        city = []
        for name in ("city.csv", "city-tail.csv"):
            with (root / name).open(encoding="utf-8") as stream:
                city.extend(csv.DictReader(stream))
        self.assertEqual(len(rail["services"]), 8)
        self.assertEqual(rail["unique_stations"], 256)
        self.close(total(self.env.years, "rail_m"), rail["installed_planning_usd_m"])
        base = self.paths["reference"]
        self.assertEqual(base["after"], [])
        for a, plan, n in zip(self.env.years, city, base["annual"], strict=True):
            self.assertEqual(int(plan["year"]), n["year"])
            self.close(a["rail_m"], float(plan["rail_capital_usd"]) / 1e6)
            self.close(a["workshop"], float(plan["rail_local_workshop_hours"]))
            self.close(n["service_pct"], 100 * a["base"]["access"])
            self.close(n["paid_h"], 14)
            for field in (
                "spend_m",
                "draw_m",
                "change_va_m",
                "ordered",
                "care_h",
                "food_t",
            ):
                self.close(n[field], 0)
            for field, source in (
                ("total_debt_m", "debt"),
                ("va_m", "va"),
                ("revenue_m", "revenue"),
                ("national_imports_m", "fx"),
                ("reserves_m", "reserves"),
                ("external_gap_m", "external_gap"),
                ("household_purchases_m", "actual_spending"),
            ):
                self.close(n[field], a["base"][source])
            grid = float(plan["rail_annual_grid_gwh"])
            self.close(grid, rail["annual_grid_gwh"] if n["year"] >= 2039 else 0)
            for result in self.paths.values():
                self.assertEqual(result["rail_id"], rail["publication_id"])
                year = [m for m in result["months"] if m["year"] == n["year"]]
                self.close(total(year, "rail_gwh"), grid)

    def test_monthly_budget_household_and_output_ledgers(self):
        for result in self.paths.values():
            debt, deposits, arrears = self.env.open_debt, self.env.open_buffer, 0
            self.assertEqual(len(result["months"]), 300)
            for i, (n, a) in enumerate(
                zip(result["annual"], self.env.years, strict=True)
            ):
                book = result["months"][12 * i : 12 * i + 12]
                for j, (m, old) in enumerate(zip(book, a["months"], strict=True)):
                    self.assertEqual((m["year"], m["month"]), (2027 + i, j + 1))
                    self.assertLessEqual(m["redirected_m"], m["collateral_m"] + 1e-6)
                    self.close(
                        m["revenue_m"] + m["debt_m"] - debt + m["arrears_m"] - arrears,
                        m["obligations_m"] + m["deposits_m"] - deposits,
                    )
                    debt, deposits, arrears = (
                        m["debt_m"],
                        m["deposits_m"],
                        m["arrears_m"],
                    )
                    self.close(
                        m["va_m"],
                        m["public_m"]
                        + m["private_m"]
                        + m["investment_m"]
                        + m["exports_m"]
                        - m["imports_m"]
                        + m["statistical_m"],
                    )
                    self.close(
                        m["household_purchases_m"] + m["household_savings_m"],
                        old["actual_purchases_m"] + m["household_change_m"],
                    )
                    self.close(
                        m["private_m"] - old["private_use_m"],
                        m["household_purchases_m"] - old["actual_purchases_m"],
                    )
                    self.close(m["statistical_m"], old["statistical_m"])
                    self.close(m["rail_gwh"], old["rail_gwh"])
                for field in (
                    "revenue_m",
                    "draw_m",
                    "redirected_m",
                    "va_m",
                    "household_purchases_m",
                ):
                    self.close(total(book, field), n[field])
                self.close(total(book, "service_payment_m"), n["loan_service_m"])
                self.close(total(book, "imports_m"), n["national_imports_m"])
                self.close(total(book, "household_change_m"), n["contribution_m"])
                self.close(total(book, "household_savings_m"), n["programme_savings_m"])
                self.close(total(book, "collateral_m"), n["budget_room_m"])
                self.close(book[-1]["supplier_receivable_m"], 0)
                self.close(debt, n["total_debt_m"])
                self.close(arrears, n["old_arrears_m"] + n["programme_arrears_m"])
                self.close(deposits, a["months"][-1]["contingency_m"] + n["treasury_m"])
                self.close(n["salaries_m"], total(a["months"], "salary_m"))
                self.close(n["pensions_m"], total(a["months"], "pensions_m"))
                self.close(n["revenue_m"], a["base"]["revenue"] + n["tax_m"])
                self.close(n["total_debt_m"], a["base"]["debt"] + n["debt_m"])
                self.close(
                    n["spend_m"],
                    fsum(
                        n[k]
                        for k in (
                            "capital_m",
                            "upkeep_m",
                            "deposit_m",
                            "service_m",
                            "loan_service_m",
                            "training_m",
                        )
                    ),
                )
                # Principal, deposits and redistribution must not create output.
                actual = (
                    n["capital_m"] - n["redirected_m"] + n["service_m"] + n["upkeep_m"]
                )
                actual += (
                    n["training_m"]
                    + n["retired_m"]
                    - n["lost_consumption_m"]
                    + n["household_imports_m"]
                    - n["imports_m"]
                )
                self.close(n["change_va_m"], actual)
                self.close(n["va_m"], a["base"]["va"] + actual)

    def test_household_and_area_rollups_use_resident_weights(self):
        places = {r["id"]: r for r in self.env.locations}
        self.assertEqual(len(places), 18)
        population = total(places.values(), "residents")
        for result in self.paths.values():
            self.assertEqual(len(result["areas"]), 450)
            for n, a in zip(result["annual"], self.env.years, strict=True):
                rows = [r for r in result["areas"] if r["year"] == n["year"]]
                self.assertEqual({r["area"] for r in rows}, set(places))
                for field in (
                    "spend_m",
                    "capital_m",
                    "draw_m",
                    "debt_m",
                    "fund_m",
                    "tax_m",
                    "imports_m",
                    "contribution_m",
                    "transfer_m",
                    "worker_h",
                    "lost_h",
                    "care_h",
                    "food_t",
                    "treated_ha",
                    "healthy_ha",
                    "participants",
                ):
                    self.close(total(rows, field), n[field])
                self.close(n["transfer_m"], 0)
                self.close(
                    n["paid_h"],
                    14 + (n["worker_h"] - n["lost_h"]) / (a["adult_m"] * 52e6),
                )
                cash = total(a["months"], "actual_purchases_m") - total(
                    a["months"], "savings_draw_m"
                )
                cash += total(a["months"], "household_cash_change_m")
                self.close(n["household_income_m"], cash + n["contribution_m"])
                self.close(n["disposable"] * a["adult_m"], n["household_income_m"])
                for k in (
                    "disposable",
                    "service_pct",
                    "secure_h",
                    "essential_pct",
                    "free_h",
                    "paid_h",
                    "service_care_h",
                    "travel_h",
                    "carer_secure_h",
                    "owner_secure_h",
                ):
                    self.close(
                        fsum(
                            r[k] * places[r["area"]]["residents"] / population
                            for r in rows
                        ),
                        n[k],
                    )
                for r in rows:
                    place = places[r["area"]]
                    w = place["residents"] / population
                    adults = w * a["adult_m"]
                    groups = r["groups"]
                    self.assertEqual(
                        {g["id"] for g in groups}, {"low", "care", "middle", "owner"}
                    )
                    self.close(total(groups, "weight"), 1)
                    for k in (
                        "disposable",
                        "paid_h",
                        "service_care_h",
                        "secure_h",
                        "essential_pct",
                    ):
                        self.close(fsum(g[k] * g["weight"] for g in groups), r[k])
                    self.close(
                        r["contribution_m"] + r["tax_m"],
                        r["wage_m"] - r["lost_earnings_m"] + r["surplus_m"],
                    )
                    self.close(
                        adults * r["disposable"],
                        cash * w * place["earnings"] + r["contribution_m"],
                    )
                    self.close(
                        r["service_care_h"] * adults * 52e6 + r["unused_care_h"],
                        r.get("care_h", 0),
                    )
                    self.close(
                        r["transfer_m"] + (n["spend_m"] - n["draw_m"]) * w,
                        r["spend_m"] - r.get("draw_m", 0),
                    )

    def test_local_orders_fund_retirement_and_match_after_2051(self):
        for case in ("linked", "freeze"):
            result = self.paths[case]
            p = result["policy"]
            retire = Counter()
            principal = Counter()
            for area, term in TERMS.items():
                pilots = feeders = fund = debt = 0
                for r, a in zip(
                    (r for r in result["areas"] if r["area"] == area),
                    self.env.years,
                    strict=True,
                ):
                    year = r["year"]
                    q = retire[area, area, year]
                    mw = retire[area, "feeder", year]
                    pilots -= q
                    feeders -= mw
                    self.close(r["installed"], pilots)
                    self.close(r["mw"], feeders)
                    self.assertLessEqual(r["units"], pilots + 1e-6)
                    self.close(r["retired_m"], retire[area, "fund", year])
                    for kind, ordered, price in (
                        (area, r["ordered"], term["cost"]),
                        ("feeder", r["ordered_mw"], 1.1),
                    ):
                        expiry = year + 1 + POLICY["lives"][kind]
                        retire[area, kind, expiry] += ordered
                        retire[area, "fund", expiry] += (
                            ordered * price * a["cost"] * p["retire_share"]
                        )
                    pilots += r["ordered"]
                    feeders += r["ordered_mw"]
                    self.close(r.get("interest_m", 0), debt * p["rate"])
                    principal[area, year + p["term"]] += r["draw_m"]
                    debt = (
                        debt * (1 + p["rate"])
                        + r["draw_m"]
                        - r.get("loan_service_m", 0)
                    )
                    fund += r["deposit_m"] - r["retired_m"]
                    self.close(r["debt_m"], debt)
                    self.close(r["fund_m"], fund)
                tail = [x for x in result["after"] if x["area"] == area]
                self.close(total(tail, "disposal_m"), fund)
                self.close(total(tail, "principal_m") + total(tail, "arrears_m"), debt)
                self.close(total(tail, "next_purchase_m"), r["renewal_m"])
                for event in tail:
                    y = event["year"]
                    self.assertGreater(y, 2051)
                    if "service" in event:
                        self.close(event["units"], retire[area, event["service"], y])
                    if "principal_m" in event:
                        self.close(event["principal_m"], principal[area, y])
                        self.close(
                            event["future_interest_m"],
                            event["principal_m"] * (y - 2051) * p["rate"],
                        )

    def test_interventions_change_output_access_work_and_displacement(self):
        base, linked, expansion = (
            self.paths[k]["annual"] for k in ("reference", "linked", "expansion")
        )
        self.assertGreater(linked[0]["capital_m"], 0)
        self.assertEqual(linked[0]["units"], 0)
        self.assertLess(linked[0]["household_income_m"], base[0]["household_income_m"])
        self.assertGreater(linked[0]["lost_h"], linked[0]["worker_h"])
        for key in (
            "food_t",
            "care_h",
            "healthy_ha",
            "participants",
            "total_debt_m",
            "va_m",
            "household_income_m",
            "service_pct",
            "secure_h",
            "lost_h",
        ):
            self.assertGreater(linked[-1][key], base[-1][key], key)
        for key in (
            "redirected_m",
            "productive_loss_m",
            "worker_h",
            "service_pct",
            "secure_h",
        ):
            self.assertGreater(expansion[-1][key], linked[-1][key], key)
        self.assertLess(expansion[-1]["free_h"], linked[-1]["free_h"])

    def test_freeze_stops_service_while_maintenance_and_interest_are_due(self):
        full = self.paths["linked"]["annual"]
        frozen = self.paths["freeze"]["annual"]
        self.assertEqual(frozen[:6], full[:6])
        for i in range(6, 9):
            row = frozen[i]
            self.assertEqual(row["year"], 2027 + i)
            self.assertGreater(row["installed"], 0)
            for k in (
                "ordered",
                "spend_m",
                "units",
                "worker_h",
                "care_h",
                "food_t",
                "treated_ha",
                "participants",
            ):
                self.close(row[k], 0)
            self.assertGreater(row["deferred_m"], 0)
            self.assertGreater(row["overdue_m"], frozen[i - 1]["overdue_m"])
            for k in ("secure_h", "service_pct", "household_income_m", "va_m"):
                self.assertLess(row[k], full[i][k])
        self.assertGreater(frozen[9]["units"], 0)
        self.assertGreater(frozen[9]["loan_service_m"], full[9]["loan_service_m"])
        self.close(frozen[9]["overdue_m"], 0)

    def test_selected_years_match_traced_path_without_mutating_backdrop(self):
        dates = (2027, 2040, 2051)
        linked = self.paths["linked"]
        short = simulate(self.env, settings("linked"), keep=dates)
        self.assertEqual(short["annual"], linked["annual"])
        self.assertEqual(
            short["areas"],
            [
                {k: v for k, v in row.items() if k != "groups"}
                for row in linked["areas"]
                if row["year"] in dates
            ],
        )
        self.assertNotIn("months", short)
        self.assertNotIn("after", short)
        self.assertEqual(
            simulate(self.env, settings("reference"), trace=True),
            self.paths["reference"],
        )

    def test_unpaid_maturities_and_later_loans_are_distinct(self):
        p = settings("linked", {"budget_path": {"2050": 0}})
        result = simulate(self.env, p, trace=True)
        close = result["annual"][-1]
        self.assertGreater(close["overdue_m"], 0)
        self.close(total(result["after"], "arrears_m"), close["overdue_m"])
        future = total(result["after"], "principal_m")
        self.assertGreater(future, 0)
        self.close(future + close["overdue_m"], close["debt_m"])

    def test_sharing_existing_surplus_changes_incidence_without_another_purchase(self):
        private, shared = (
            simulate(self.env, settings(k), trace=True) for k in ("private", "shared")
        )
        for a, b in zip(private["annual"], shared["annual"], strict=True):
            for key in (
                "va_m",
                "spend_m",
                "household_income_m",
                "total_debt_m",
                "service_pct",
                "worker_h",
            ):
                self.close(a[key], b[key])
        self.assertGreater(
            shared["annual"][-1]["low_secure_h"], private["annual"][-1]["low_secure_h"]
        )

        def cash(result):
            return {
                g["id"]: g["disposable"]
                for row in result["areas"]
                if row["area"] == "Nineveh" and row["year"] == 2051
                for g in row["groups"]
            }

        before, after = cash(private), cash(shared)
        self.assertGreater(after["low"], before["low"])
        self.assertLess(after["owner"], before["owner"])
