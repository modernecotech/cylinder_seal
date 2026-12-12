"""Matched funding and cash flow tests for additional grid purchases."""

import unittest
from itertools import product
from math import fsum

from choices import run
from choices.infrastructure import Infrastructure
from model import Data


def facility(**settings):
    return Infrastructure(
        {
            "infra_m": 100,
            "infra_grant_share": 0,
            "infra_grant_line_m": 500,
            "infra_loan_line_m": 500,
            "infra_rate": 0.03,
            "infra_years": 8,
            "depreciation": 0.03,
            "inflation": 0.03,
        }
        | settings
    )


class GridFunding(unittest.TestCase):
    def test_equally_funded_projects_have_different_obligations(self):
        for share in (0, 1):
            f = facility(infra_grant_share=share)
            rows = [f.settle(y, f.quote(y)) for y in range(2027, 2052)]
            self.assertEqual([r["infra_capital_m"] for r in rows], [100] * 5 + [0] * 20)
            self.assertEqual(sum(r["infra_grant_m"] for r in rows), 500 * share)
            self.assertEqual(sum(r["infra_new_m"] for r in rows), 500 * (1 - share))
            self.assertEqual(sum(r["infra_paid_m"] for r in rows), 500 * (1 - share))
            self.assertAlmostEqual(
                sum(r["infra_interest_m"] for r in rows), 67.5 * (1 - share)
            )
            self.assertEqual(rows[0]["infra_interest_m"], 0)
            self.assertEqual(rows[-1]["infra_closing_m"], 0)
            self.assertEqual(f.runoff(), [])

    def test_partial_draw_preserves_commitment_and_split(self):
        f = facility(
            infra_grant_share=0.25, infra_grant_line_m=30, infra_loan_line_m=120
        )
        self.assertEqual(f.quote(2027), 100)
        self.assertEqual(f.quote(2027), 100)
        r = f.settle(2027, 40)
        self.assertEqual((r["infra_grant_m"], r["infra_new_m"]), (10, 30))
        self.assertEqual(
            (r["infra_unused_grant_m"], r["infra_unused_loan_m"]), (20, 90)
        )
        self.assertEqual(f.quote(2028), 80)
        with self.assertRaises(ValueError):
            f.settle(2028, 81)
        f.settle(2028, 80)
        self.assertEqual(f.quote(2029), 0)
        self.assertGreater(f.settle(2029, 0)["infra_paid_m"], 0)

    def test_revaluation_and_repayment_beyond_horizon(self):
        f = facility(
            infra_years=2, inflation=0, depreciation=0.1, infra_loan_line_m=100
        )
        f.settle(2051, 100)
        schedule = f.runoff()
        self.assertEqual([r["year"] for r in schedule], [2052, 2053])
        first, last = schedule
        self.assertAlmostEqual(first["infra_revaluation_m"], 10)
        self.assertAlmostEqual(first["infra_interest_m"], 3.3)
        self.assertAlmostEqual(first["infra_paid_m"], 55)
        self.assertAlmostEqual(last["infra_paid_m"], 60.5)
        self.assertAlmostEqual(last["infra_closing_m"], 0)
        self.assertEqual(f.runoff(), schedule)
        self.assertEqual(f.quote(2052), 0)
        self.assertEqual({"year": 2052, **f.settle(2052, 0)}, first)
        self.assertEqual(f.quote(2053), 0)

    def test_draw_and_debt_identities_for_partial_orders(self):
        # Exercise zero, exhausted and partly used lines, idle years and late maturities.
        for grant, loan, split, years, fx, rate in product(
            (0, 0.25, 500),
            (0, 100, 500),
            (0, 0.25, 0.5, 1),
            (1, 8, 26),
            (0, 0.09),
            (0, 0.03),
        ):
            f = facility(
                infra_grant_share=split,
                infra_grant_line_m=grant,
                infra_loan_line_m=loan,
                infra_years=years,
                depreciation=fx,
                infra_rate=rate,
            )
            rows = [f.settle(y, f.quote(y) * ((y % 4) / 3)) for y in range(2027, 2052)]
            rows.extend(f.runoff())
            grants = fsum(r["infra_grant_m"] for r in rows)
            loans = fsum(r["infra_new_m"] for r in rows)
            self.assertAlmostEqual(
                grants, split * fsum(r["infra_capital_m"] for r in rows)
            )
            self.assertAlmostEqual(grant, grants + rows[-1]["infra_unused_grant_m"])
            self.assertAlmostEqual(loan, loans + rows[-1]["infra_unused_loan_m"])
            self.assertAlmostEqual(
                loans + fsum(r["infra_revaluation_m"] for r in rows),
                fsum(r["infra_paid_m"] for r in rows),
            )
            self.assertEqual(rows[-1]["infra_closing_m"], 0)

    def test_validate_terms_draws_and_timing(self):
        for bad in (
            {"infra_years": 0},
            {"infra_years": 1.5},
            {"infra_grant_share": 1.1},
            {"infra_rate": -0.1},
            {"infra_loan_line_m": float("nan")},
        ):
            with self.assertRaises(ValueError):
                facility(**bad)
        f = facility(infra_loan_line_m=0)
        for bad in (1, 1e-12, -1, True, float("nan")):
            with self.assertRaises(ValueError):
                f.settle(2027, bad)
        f.settle(2027, 0)
        for invalid in (2027, 2029):
            with self.assertRaises(ValueError):
                f.settle(invalid, 0)


class NationalGrid(unittest.TestCase):
    def test_dedicated_currency_cannot_be_borrowed_by_other_orders(self):
        changes = {
            "foreign_share": 1,
            "infra_m": 100,
            "infra_grant_line_m": 500,
            "public_m": 1000,
        }
        d = Data()
        r = run(d, "fx_owner", changes=changes)
        y = r["annual"][0]
        b = r["funding"][0]
        self.assertAlmostEqual(y["committed"], 0)
        self.assertAlmostEqual(y["additional_grid_m"], 100)
        self.assertAlmostEqual(y["private_m"], 55)
        self.assertAlmostEqual(b["national_fx_m"], 0)
        self.assertAlmostEqual(b["direct_fx_m"], 100 * 0.60 + 55 * 0.38)
        self.assertAlmostEqual(b["purchase_imports_m"], b["direct_fx_m"])
        limited = run(d, "fx_owner", changes=changes | {"import_cap_m": 10})
        small = limited["funding"][0]
        self.assertAlmostEqual(small["purchase_imports_m"], 10)
        self.assertAlmostEqual(small["direct_fx_m"], 10)
        self.assertAlmostEqual(
            small["infra_grant_m"] * 0.6 + small["foreign_new_m"] * 0.38, 10
        )
        self.assertLess(small["infra_grant_m"], 100)
        self.assertLess(small["foreign_new_m"], 55)

    def test_grid_loans_reach_the_treasury_regions_and_future_years(self):
        d = Data()
        result = run(
            d,
            "infra_grant",
            changes={"infra_years": 28, "infra_grant_share": 0, "depreciation": 0.07},
        )
        for y, b in zip(result["annual"], result["funding"], strict=True):
            months = [v for v in result["monthly"] if v["year"] == y["year"]]
            regions = [v for v in result["regions"] if v["year"] == y["year"]]
            self.assertAlmostEqual(
                fsum(r["infrastructure_m"] for r in regions), b["infra_new_m"]
            )
            self.assertAlmostEqual(
                fsum(r["allocation_m"] for r in regions), b["infra_new_m"]
            )
            self.assertAlmostEqual(
                fsum(m["additional_grid_m"] for m in months), b["infra_new_m"]
            )
            self.assertAlmostEqual(
                fsum(m["grid_principal_m"] for m in months), b["infra_paid_m"]
            )
            self.assertAlmostEqual(
                fsum(m["grid_interest_m"] for m in months), b["infra_interest_m"]
            )
            base = d.g["expense"] - d.g["interest"]
            self.assertAlmostEqual(
                fsum(m["obligations_m"] - m["interest_m"] for m in months),
                base + b["infra_paid_m"] + b["infra_interest_m"],
            )
            self.assertAlmostEqual(
                b["infra_revaluation_m"], b["infra_opening_m"] * (1.07 / 1.03 - 1)
            )
            self.assertAlmostEqual(months[-1]["grid_debt_m"], b["infra_closing_m"])
            self.assertAlmostEqual(
                y["public_debt_total_m"], y["debt"] + b["infra_closing_m"]
            )
        future = result["grid_runoff"]
        self.assertGreater(future[0]["infra_opening_m"], 0)
        self.assertAlmostEqual(
            future[0]["infra_opening_m"], result["annual"][-1]["grid_debt_m"]
        )
        self.assertAlmostEqual(future[-1]["infra_closing_m"], 0)
