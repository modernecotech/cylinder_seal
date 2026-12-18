"""The 2050 objective must be earned in national outcomes and funded delivery."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.audit import verify_prosperity
from iraq.life import attainment, gateway_terms, replay
from iraq.life.human import HDI_GOAL, IRAQ, LAST_FLOOR, NORWAY, NORWAY_STRESS, REFERENCE, ahead, indices


class TargetTest(TestCase):
    def test_benchmarks_are_separate_from_response(self):
        for row in IRAQ, NORWAY:
            score = indices(*(row[k] for k in ("life_years", "expected_school_years",
                                               "mean_school_years", "gni_ppp")))["hdi"]
            self.assertEqual(round(score, 3), row["hdi"])
        self.assertEqual(LAST_FLOOR, .974)
        self.assertEqual((NORWAY_STRESS, HDI_GOAL), (.991, .992))
        self.assertLess(indices(**REFERENCE, gni_ppp=75000)["hdi"], NORWAY["hdi"])
        self.assertIsNone(ahead(1, None))
        self.assertFalse(ahead(.9911, .991))
        self.assertTrue(ahead(.992, .991))

    def test_required_schooling_inverts_the_index(self):
        for score in (.974, .98, .992, 1):
            need = attainment.threshold(85, 18, 75000, score)
            self.assertAlmostEqual(indices(85, 18, need, 75000)["hdi"], score)
        self.assertIsNone(attainment.threshold(75, 18, 75000))
        self.assertIsNone(attainment.threshold(85, 18, 100))
        self.assertIsNone(attainment.threshold(85, 12, 75000))

    def test_demographic_coverage_and_bids(self):
        self.assertEqual(list(attainment.AGE), list(range(2026, 2051)))
        self.assertEqual(attainment.AGE[2050]["age_25_plus"], 40160438)
        for change in (dict(adult_uptake=1.1), dict(study_year_usd=0), dict(provider_share=-1),
                       dict(annual_health_usd=float("nan")), dict(completion=2), dict(tender=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                attainment.validate(attainment.terms() | change)


class ProgrammeTest(TestCase):
    @classmethod
    def setUpClass(cls):
        t = gateway_terms()
        cls.rule = t["policy"]["attainment"] = attainment.terms() | dict(tender=True)
        cls.prosperity = t["policy"]["prosperity"]
        r = replay(**t)
        cls.rows = r["programme_attainment"]
        cls.years = r["national"][1:]
        cls.months = r["programme_monthly"]

    def account(self, months=None, **kwargs):
        return attainment.account(self.years, self.months if months is None else months,
                                  self.rule | kwargs, self.prosperity["weights"]["science"], 1300)

    def test_annual_funding_and_no_second_design_claim(self):
        self.assertEqual(len(self.rows), 24)
        self.assertTrue(any(m["attainment_m"] > 0 for m in self.months))
        for i, (r, y) in enumerate(zip(self.rows, self.years, strict=True)):
            period = self.months[i*12:i*12+12]
            self.assertAlmostEqual(y["attainment_bn"], fsum(m["attainment_m"] for m in period)/1000)
            self.assertAlmostEqual(r["health_cost_m"]+r["study_cost_m"]+r["unassigned_m"],
                                   y["attainment_bn"]*1000)
            self.assertAlmostEqual(y["hdi_programme"], r["hdi"])
            self.assertLessEqual(r["completions_m"], r["returning_m"])
            self.assertLessEqual(r["youth_enrolled_m"]+r["returning_m"], r["school_places_m"]+1e-6)
            for m in period:
                self.assertLessEqual(m["attainment_m"], m["attainment_bid_m"]+1e-7)
                self.assertAlmostEqual(m["technology_m"], (m["partnership_m"]-m["attainment_m"])
                                       * self.prosperity["weights"]["technology"])
        altered = deepcopy(self.months[:12])
        altered[-1]["attainment_m"] = altered[-1]["attainment_bid_m"]+100
        with self.assertRaises(ValueError):
            verify_prosperity(self.years[0], altered, self.prosperity)

    def test_first_health_effect_lags_and_only_completed_schooling_counts(self):
        first = next(i for i, r in enumerate(self.rows) if r["health_reach_m"] > 0)
        self.assertEqual(self.rows[first]["life_years"], self.years[first]["life_years"])
        self.assertGreater(self.rows[first+1]["life_years"], self.years[first+1]["life_years"])
        for r, y in zip(self.account(completion=0), self.years, strict=True):
            self.assertEqual(r["mean_school_years"], y["mean_school_years"])
        for r, y in zip(self.account(provider_share=0), self.years, strict=True):
            self.assertEqual(r["hdi"], y["hdi_conditional"])
            self.assertEqual(r["assigned_iqd_tn"], 0)

    def test_unpaid_month_blocks_new_full_year_credits(self):
        months = deepcopy(self.months)
        months[-1]["attainment_m"] = 0
        final = self.account(months)[-1]
        self.assertEqual(final["completions_m"]+final["health_reach_m"], 0)
        self.assertAlmostEqual(final["recognised_stock_m"], final["opening_extra_years_m"])
        self.assertLess(final["opening_extra_years_m"], self.rows[-2]["recognised_stock_m"])
        with self.assertRaises(ValueError):
            self.account(months[:-1])
