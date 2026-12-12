"""Cross-check the nominal federal accounts and the separate USD calendar experiment."""

import unittest
from math import fsum

import fiscal
from model import Data, simulate


class Budget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Data()
        cls.history = fiscal.replay(fiscal.records(), cls.d.a)
        cls.weights = fiscal.calendars(cls.history)
        cls.run_central = simulate(cls.d, "Mixed", "Central")

    def timing(self, case):
        return fiscal.liquidity(case, self.d.g["investment"], self.d.p["cash_buffer_m"], self.weights)

    def test_flow_reset_revisions_and_debt_carry(self):
        h = self.history
        self.assertEqual(h[11]["krg_line_m_iqd"], -2326581)
        self.assertLess(h[11]["other_receipts_m_iqd"], 0)
        self.assertEqual(h[12]["revenue_m_iqd"], 8040324)
        self.assertEqual(h[12]["internal_debt_change_m_iqd"], -8591)
        self.assertEqual(h[18]["investment_m_iqd"], 9117490)
        self.assertEqual(h[18]["financing_need_m_iqd"], 10590058)
        self.assertEqual(sum(r["financing_need_m_iqd"] for r in h[12:]), 17042689)
        self.assertEqual(sum(r["unexplained_m_iqd"] for r in h[12:]), 9577720)
        # Each flow can be summed back to each publication, including the negative revisions.
        for i, original in enumerate(fiscal.records()):
            for column, total in original.items():
                if "_ytd_" in column:
                    self.assertEqual(
                        total, sum(r[column.replace("_ytd_", "_")] for r in h[i // 12 * 12 : i + 1])
                    )

    def test_gaps_and_wrong_perimeters_fail(self):
        for key, message in [
            ("month", "calendar"),
            ("balance_ytd_m_iqd", "imbalance"),
            ("current_ytd_m_iqd", "spending"),
            ("transport_ytd_m_iqd", "investment"),
            ("internal_debt_end_m_iqd", "prior year"),
        ]:
            rows = fiscal.records()
            rows[11][key] += 1
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                fiscal.replay(rows, self.d.a)

    def test_holdout_errors_and_report_difference(self):
        checks = fiscal.backtest(self.history, self.d.a["cbi_report"])
        flat, repeat = [r for r in checks if r["line"] == "financing_need"]
        self.assertEqual(flat["error_m_iqd"], -7289449)
        self.assertAlmostEqual(flat["monthly_mae_m_iqd"], 2507654 + 1 / 12)
        self.assertGreater(repeat["monthly_mae_m_iqd"], flat["monthly_mae_m_iqd"])
        vintage = [r for r in checks if r["monthly_mae_m_iqd"] is None]
        self.assertEqual([r["error_m_iqd"] for r in vintage], [-6, -36, -46, 75])

    def test_smoothing_investment_can_delay_bills(self):
        summaries, detail = self.timing(self.run_central)
        self.assertEqual(len(detail), 25 * 5 * 12)
        series = {r["calendar"]: r for r in summaries if r["year"] == 2035}
        self.assertEqual(series["2025 paired"]["peak_unpaid_m"], 0)
        even = series["2025 even"]
        self.assertEqual(even["peak_month"], 5)
        self.assertAlmostEqual(even["peak_unpaid_m"], 859.54, places=2)
        self.assertEqual(even["unpaid_months"], 2)
        self.assertEqual(even["closing_unpaid_m"], 0)
        self.assertAlmostEqual(even["closing_cash_m"], 4000)
        self.assertEqual(even["outside_ordinary_m"], 0)

    def test_ordinary_capital_only_and_stock_identity_under_shock(self):
        case = simulate(self.d, "Mixed", "Oil disruption")
        summaries, detail = self.timing(case)
        for i, s in enumerate(summaries):
            rows = detail[12 * i : 12 * (i + 1)]
            balance = s["opening_cash_m"] - s["opening_unpaid_m"]
            year = case["annual"][s["year"] - self.d.p["start"]]
            ordinary = self.d.g["investment"] - year["ceiling"] - year["rail"]
            self.assertAlmostEqual(fsum(r["ordinary_m"] for r in rows), ordinary)
            for r in rows:
                m = case["monthly"][(s["year"] - self.d.p["start"]) * 12 + r["month"] - 1]
                self.assertAlmostEqual(r["due_m"] - r["ordinary_m"], m["obligations_m"] - ordinary / 12)
                balance += r["net_funding_m"] + r["revenue_m"] - r["due_m"]
                self.assertAlmostEqual(balance, r["cash_m"] - r["unpaid_m"], places=5)
                self.assertEqual(r["cash_m"] * r["unpaid_m"], 0)
            self.assertAlmostEqual(year["arrears"], s["closing_unpaid_m"], places=5)
            if s["year"] == 2031:
                self.assertGreater(s["opening_unpaid_m"], 0)
                self.assertGreater(s["outside_ordinary_m"], 0)

    def test_public_receipts_are_distinct_from_export_sales(self):
        case = simulate(self.d, "Mixed", "Lower public oil receipts")
        self.assertAlmostEqual(self.d.receipt_factor, 108412262 / 125285097)
        for row, ref in zip(case["monthly"], self.run_central["monthly"], strict=True):
            active = 2030 <= row["year"] <= 2034
            self.assertAlmostEqual(
                row["oil_m"], ref["oil_m"] * (self.d.receipt_factor if active else 1)
            )
            if row["year"] <= 2031:
                self.assertAlmostEqual(row["exports_m"], ref["exports_m"])
        years = {row["year"]: row for row in case["annual"]}
        self.assertEqual(years[2030]["arrears"], 0)
        self.assertGreater(years[2031]["arrears"], 400)
        self.assertEqual(years[2032]["committed"], 0)
        self.assertAlmostEqual(years[2034]["arrears"], 9705.5, places=1)
        self.assertEqual(years[2036]["arrears"], 0)
        self.assertGreater(years[2037]["committed"], 0)
        self.assertEqual(sum(row["service_gap"] for row in years.values()), 0)

    def test_reject_retiming_that_creates_revenue(self):
        invalid = {k: v.copy() for k, v in self.weights.items()}
        invalid["2025 even"][0] = (0.5, 1 / 12)
        with self.assertRaisesRegex(ValueError, "changed annual"):
            fiscal.liquidity(self.run_central, self.d.g["investment"], 4000, invalid)
