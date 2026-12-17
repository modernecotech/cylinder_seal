"""Census, labour, income, coverage and currency reconciliation for all of Iraq."""

import unittest
from math import fsum

from iraq.life import handover_terms, replay
from iraq.life.handover import (
    LEDGERS,
    audit,
    bridge,
    exchange,
    production_share,
    validate,
    insurance,
)
from iraq.life.handover_report import december, national_rows
from iraq.life.provision import verify_expansion
from model import table


def national_run(**changes):
    terms = handover_terms()
    terms["policy"]["handover"].update(changes)
    return replay(**terms)


def entry(month, **change):
    return (
        dict(
            month=month,
            source="pay-" + month,
            employer="P",
            task="assembly",
            hours=100,
            earnings_iqd=700000,
            choice="unchanged",
            notice=None,
            appeal="none",
            provider=None,
            completed=False,
            foreign_wage_usd=0,
            remittance_usd=0,
            spent_usd=0,
            sale_usd=0,
            spent_iqd=0,
        )
        | change
    )


def linked(*months):
    return dict(
        resident_id="T",
        group="Lower income",
        area="Nineveh",
        opening_iqd=0,
        opening_usd=0,
        months=list(months),
    )


class NationalHandover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenario = national_run()
        cls.rule = handover_terms()["policy"]["handover"]
        cls.book = {
            k.removeprefix("programme_"): v
            for k, v in cls.scenario.items()
            if k.startswith("programme_")
        }

    def test_every_resident_every_month(self):
        areas = {r["area"] for r in table("governorates")}
        self.assertEqual(len(self.book["regional_provision"]), len(areas) * 288)
        for name in LEDGERS:
            self.assertEqual(len(self.book[name]), 288)
        for i, r in enumerate(self.book["resident_provision"]):
            expected = self.scenario["national"][1 + i // 12]["residents_m"] * 1e6
            self.assertAlmostEqual(r["people"], expected, places=5)
            region = self.book["regional_provision"][i * len(areas) : (i + 1) * len(areas)]
            self.assertEqual({g["area"] for g in region}, areas)
            self.assertAlmostEqual(fsum(g["people"] for g in region), expected, places=5)
            self.assertTrue(all(g["common_iqd"] == r["common_iqd"] for g in region))
            self.assertAlmostEqual(r["common_iqd"] * expected / 1.3e9, r["basic_m"] + r["dividend_m"])
            self.assertGreater(r["care_m"], 0)
            self.assertEqual(r["physical_access"], "unverified")
        self.assertGreater(december(self.scenario, 2027)["people"], 48e6)
        self.assertGreater(december(self.scenario, 2050)["people"], 64e6)

    def test_whole_payroll_and_protection(self):
        for m, w, p, s in zip(self.book["monthly"], *(self.book[k] for k in LEDGERS[:3]), strict=True):
            self.assertAlmostEqual(m["salary_m"] + m["private_earnings_m"], w["payroll_m"])
            self.assertEqual(m["paid_jobs"], w["paid_fte"])
            self.assertGreaterEqual(w["prior_paid_fte"] + 1e-6, w["released_fte"])
            self.assertAlmostEqual(
                w["opening_exposed_fte"] + w["released_fte"] - w["returning_fte"], w["exposed_fte"]
            )
            self.assertGreaterEqual(s["paid_m"] + s["offset_m"] + 1e-6, s["loss_m"])
            self.assertAlmostEqual(p["transition_m"], s["paid_m"])
            self.assertLessEqual(s["registered_paid_m"], s["paid_m"] + 1e-6)
            self.assertAlmostEqual(s["outstanding_m"], 0)
            self.assertLessEqual(m["worker_cash_m"], m["worker_liquidity_m"] + 1e-6)
            self.assertLessEqual(m["gain_dividend_paid_m"], m["resident_distribution_m"] + 1e-6)
        self.assertEqual(self.book["transition_support"][0]["due_m"], 0)
        self.assertGreater(max(r["exposed_fte"] for r in self.book["worker_roles"]), 3e6)
        self.assertGreater(fsum(m["worker_bridge_m"] for m in self.book["monthly"]), 1e6)
        self.assertEqual(sum(r["training_cost_m"] for r in self.book["transition_support"]), 0)

    def test_growth_and_delivery_are_counted_once(self):
        self.assertEqual(production_share([0, 20], [0.5, 0.5], 100, 100, 0)[0], 0)
        self.assertEqual(production_share([10, 20], [0.5, 0.5], 100, 80, 80)[1], 0)
        self.assertEqual(production_share([10, 20], [0.5, 0.5], 100, 80, 20), (20, 0.6))
        self.assertEqual(self.book["resident_provision"][0]["dividend_iqd"], 0)
        self.assertGreater(self.book["resident_provision"][-1]["dividend_iqd"], 0)
        for p in self.book["resident_provision"]:
            self.assertAlmostEqual(
                p["settled_orders_m"],
                fsum(p[k + "_m"] for k in ("basic", "care", "elective", "catchup")),
            )
            self.assertAlmostEqual(
                p["opening_wallet_m"] + p["other_income_m"] - p["ordinary_spent_m"],
                p["closing_wallet_m"],
            )

    def test_changed_population_still_accounts_for_everyone(self):
        from iraq.life.catalogue import PATHS

        t = handover_terms()
        t["population"] = next(k for k in PATHS if k != t["population"])
        run = replay(**t)
        for i, y in enumerate(run["national"][1:]):
            self.assertAlmostEqual(
                run["programme_resident_provision"][12 * i]["people"], y["residents_m"] * 1e6, places=5
            )
        self.assertNotEqual(december(run, 2050)["people"], december(self.scenario, 2050)["people"])

    def test_unpaid_claim_carried_to_following_month(self):
        # Stress the national priority queue with a senior liability large
        # enough to exhaust cash in the first month of displacement.
        run = national_run(initial_worker_rights_m=55000)
        support = run["programme_transition_support"]
        i = next(i for i, r in enumerate(support) if r["due_m"] > 1)
        a, b = support[i : i + 2]
        self.assertGreater(a["rights_outstanding_m"], 0)
        self.assertEqual(b["rights_outstanding_m"], 0)
        self.assertGreater(a["due_m"], 0)
        self.assertEqual(a["paid_m"], 0)
        self.assertEqual(b["opening_claim_m"], a["due_m"])
        self.assertAlmostEqual(b["paid_m"], a["due_m"] + b["due_m"])

    def test_fx_held_separately_and_salary_not_an_export(self):
        foreign = self.book["personal_fx"]
        self.assertAlmostEqual(foreign[-1]["closing_usd_m"], 24 * 696.3)
        self.assertEqual(fsum(r["sold_usd_m"] for r in foreign), 0)
        for r in foreign:
            self.assertAlmostEqual(r["foreign_wage_usd_m"] + r["remittance_usd_m"], 696.3 / 12)
        for r in self.book["monthly"]:
            self.assertAlmostEqual(
                r["seller_net_fx_m"], r["export_payroll_exchange_m"] + r["seller_other_fx_m"]
            )
            self.assertAlmostEqual(r["export_payroll_iqd_m"], r["export_payroll_exchange_m"] * 1300)

    def test_elected_sale_from_savings_and_insufficient_balance(self):
        self.assertEqual(exchange(30, 0, 10, 0.5, 1300, 0)["closing_usd"], 40)
        with self.assertRaises(ValueError):
            exchange(12, 0, 0, 0, 1300, elected=13)
        person = linked(
            entry("2027-01", foreign_wage_usd=100, remittance_usd=200),
            entry("2027-02", sale_usd=200, spent_usd=75, spent_iqd=500000),
        )
        person["opening_usd"] = 25
        run = national_run(register=[person], initial_worker_rights_m=10)
        first, second = run["programme_personal_fx"][:2]
        self.assertEqual(first["sold_usd_m"], 0)
        self.assertAlmostEqual(second["closing_usd_m"], 696.3 / 6 - 250 / 1e6)
        self.assertAlmostEqual(second["converted_iqd_m"], 0.26)
        a, b = run["programme_linked_residents"]
        self.assertEqual(a["closing_usd"], 325)
        self.assertAlmostEqual(b["closing_usd"], 50)
        self.assertAlmostEqual(b["closing_iqd"], 700000 * 2 + b["dividend_iqd"] + 260000 - 500000)
        for s in run["programme_statements"]:
            self.assertAlmostEqual(
                s["linked_credit_iqd"] * s["people"],
                260000 if s["year"] == 2027 and s["month"] == 2 and s["group"] == "Lower income" else 0,
            )
        rights = run["programme_transition_support"]
        self.assertEqual(rights[0]["rights_outstanding_m"], 10)
        self.assertEqual(rights[1]["rights_paid_m"], 10)
        for y in run["national"][1:]:
            self.assertAlmostEqual(
                y["closing_fx_bn"],
                y["opening_fx_bn"]
                + y["trade_bn"]
                + y["net_financing_bn"]
                + y["personal_conversion_bn"]
                - y["foreign_returns_bn"],
            )

    def test_local_failure_cannot_disappear_into_an_average(self):
        t = handover_terms()
        t["policy"]["handover"]["transfer_uptake"] = 0
        t["policy"]["handover"]["local"] = {
            "Nineveh": dict(price=1.25, access=1, wait_days=1, agreed_days=7, quality=True),
            "Anbar": dict(price=1, access=1, wait_days=30, agreed_days=7, quality=True),
        }
        t["policy"]["basket_stock"] = {"2050-06": {"Food and eating at home": 0}}
        run = replay(**t)
        regions = run["programme_regional_provision"]
        for r in regions:
            if r["area"] in ("Nineveh", "Anbar"):
                self.assertLess(r["coverage"], 1)
                self.assertFalse(r["financial_coverage"])
            if r["area"] == "Anbar":
                self.assertEqual(r["service_real_iqd"], 0)
        records = run["programme_resident_provision"]
        self.assertAlmostEqual(
            records[0]["short_people"],
            fsum(r["people"] for r in regions[:18] if r["area"] in ("Nineveh", "Anbar")),
        )
        self.assertAlmostEqual(records[-7]["short_people"], records[-7]["people"])
        self.assertGreater(records[-7]["missing_goods"], 0)
        self.assertAlmostEqual(
            records[-7]["dividend_m"], run["programme_monthly"][-8]["dividend_reserved_m"]
        )
        self.assertGreater(run["programme_transition_support"][-7]["due_m"], 0)

    def test_convergence_is_conditional(self):
        self.assertEqual(bridge(100, 101, 100, 0.25), 99.75)
        self.assertEqual(bridge(100, 300, 100, 0.5), 0)
        self.assertEqual(bridge(100, 299, 100, 0.5), 0.5)
        end = december(self.scenario, 2050)
        self.assertEqual(end["due_m"], 0)
        self.assertGreater(end["care_premium_m"], 0)
        self.assertAlmostEqual(end["care_transfer_fte"], end["exposed_fte"])
        self.assertAlmostEqual(end["replaced_m"], end["insured_real_m"] * end["price"])
        declined = december(national_run(transfer_uptake=0), 2050)
        self.assertEqual(declined["care_transfer_fte"], 0)
        self.assertEqual(declined["care_premium_m"], 0)
        self.assertGreater(declined["due_m"], 0)
        self.assertTrue(declined["provision_met"])
        run = national_run(transfer_uptake=0, count_dividend=True)
        self.assertLess(december(run, 2050)["due_m"], declined["due_m"])

    def test_full_provision_requires_real_services(self):
        rows = list(national_rows(self.scenario))
        self.assertTrue(all(r["minimum_without_pay"] for r in rows))
        self.assertFalse(rows[0]["provision_met"])
        self.assertEqual(rows[0]["care_hire_h"], 0)
        self.assertGreater(rows[0]["care_graduated_fte"], 0)
        self.assertTrue(all(r["provision_met"] for r in rows[-12 * 12 :]))
        self.assertTrue(all(r["physical_access"] == "unverified" for r in rows))
        self.assertTrue(any(r["care_met"] and not r["provision_met"] for r in rows))
        t = handover_terms()
        t["policy"]["care_staffing"]["mentor_share"] = 0
        run = replay(**t)
        self.assertTrue(all(m["care_hire_h"] == 0 for m in run["programme_monthly"]))
        last = december(run, 2050)
        self.assertTrue(last["minimum_without_pay"])
        self.assertFalse(last["provision_met"])
        self.assertGreater(last["care_gap_h"], 0)

    def test_seasonal_farming_and_paid_staff(self):
        months = self.book["monthly"]
        self.assertTrue(any(m["withdrawn_mm3"] > m["water_authorised_mm3"] / 12 for m in months))
        for i in range(0, 288, 12):
            year = months[i : i + 12]
            self.assertLessEqual(
                fsum(m["withdrawn_mm3"] for m in year), year[0]["water_authorised_mm3"] + 1e-6
            )
            self.assertTrue(all(m["water_short_mm3"] < 1e-6 for m in year))
        policy = handover_terms()["policy"]["care_staffing"]
        for k in (
            "care_premium_m",
            "care_next_fte",
            "care_grid_gwh",
            "care_posts_fte",
            "care_hire_pay_m",
            "water_schedule_mm3",
            "care_qualified_fte",
            "care_training_h",
        ):
            bad = months[:-1] + [months[-1] | {k: months[-1][k] + 1}]
            with self.subTest(k=k), self.assertRaises(ValueError):
                verify_expansion(self.book | {"monthly": bad}, policy)

    def test_care_recruitment_follows_provider_offers_month_by_month(self):
        t = handover_terms()
        policy = t["policy"]["care_staffing"]
        site = dict(site="S", source="roster", equipped_h=12000, qualified_h=11000, accepted_h=10000)
        policy["rosters"] = {"2035-03": [site]}
        r = replay(**t)
        self.assertTrue(
            all(
                m["care_hire_h"] == 0
                for m in r["programme_monthly"]
                if (m["year"], m["month"]) != (2035, 3)
            )
        )
        h = fsum(m["care_hire_h"] for m in r["programme_monthly"])
        self.assertGreater(h, 0)
        self.assertLessEqual(h, 10000.000001)
        for bad in (
            {"2035-04": [site], "2035-03": [site]},
            {"2035-03": [site | dict(accepted_h=12000)]},
        ):
            policy["rosters"] = bad
            with self.assertRaises(ValueError):
                replay(**t)

    def test_pre_expansion_is_still_replayable(self):
        run = replay(**handover_terms(expand=False))
        last = december(run, 2050)
        self.assertFalse(last["provision_met"])
        self.assertGreater(last["due_m"], 0)
        self.assertAlmostEqual(run["national"][-1]["care_need_share"], 0.1558, places=4)

    def test_dividend_is_lagged_cash_with_no_hours_multiplier(self):
        last = 0
        for m, p in zip(self.book["monthly"], self.book["resident_provision"], strict=True):
            self.assertAlmostEqual(p["dividend_m"], last)
            self.assertAlmostEqual(p["elective_m"], m["family_issue_m"])
            self.assertAlmostEqual(p["dividend_m"] + p["basic_m"], p["common_m"])
            last = m["dividend_rate"] * m["net_productive_m"]
        m = self.book["monthly"][11]
        self.assertEqual(m["net_hours_share"], 0)
        self.assertGreater(m["dividend_paid_m"], 0)

    def test_insurance_collection_and_insolvency(self):
        self.assertEqual(insurance(self.rule, 10, 4, 9, 0)["outstanding_m"], 3)
        r = national_run(collection_rate=0)
        for m, s in zip(r["programme_monthly"], r["programme_transition_support"], strict=True):
            self.assertEqual(s["paid_m"], 0)
            if s["outstanding_m"]:
                self.assertEqual(m["resident_due_m"], 0)
        self.assertGreater(s["outstanding_m"], 0)

    def test_documented_mutual_never_imputes_an_employer_payment(self):
        r = national_run(employer_returns=[])
        for s in r["programme_transition_support"]:
            self.assertEqual(s["contribution_m"], 0)
            self.assertEqual(s["paid_m"], 0)
            self.assertEqual(s["assessment_m"], s["unassigned_m"])
        self.assertGreater(s["outstanding_m"], 0)

    def test_mutual_uses_receipts_once_and_reconciles_every_gap(self):
        entry = dict(
            month="2028-02",
            employer="P",
            statement="F1",
            payroll_iqd=1000000,
            liquid_iqd=7800000000,
            assessed_iqd=13000000000,
            paid_iqd=5200000000,
            receipt="R1",
            follow_up="case1",
        )
        # January's unpaid claim comes first. No inferred collections from other firms.
        terms = dict(employer_returns=[entry], collection_rate=0)
        r = national_run(**terms)
        rows = r["programme_transition_support"]
        self.assertGreater(rows[12]["outstanding_m"], 4)
        s = rows[13]
        self.assertEqual(s["contribution_m"], 4)
        self.assertEqual(s["prior_paid_m"], 4)
        self.assertEqual(s["liquidity_gap_m"], 4)
        self.assertEqual(s["collection_gap_m"], 2)
        self.assertAlmostEqual(s["unassigned_m"], s["assessment_m"] - 10)
        self.assertEqual(fsum(m["worker_contribution_m"] for m in r["programme_monthly"]), 4)
        self.assertEqual(fsum(m["paid_m"] for m in rows), 4)
        book = {k.removeprefix("programme_"): v for k, v in r.items() if k.startswith("programme_")}
        book["employer_receipts"][0]["paid_iqd"] += 1
        with self.assertRaisesRegex(ValueError, "employer accounts"):
            audit(book, self.rule | terms, 1300)
        for extra in (dict(paid_iqd=8e9), dict(receipt=None), dict(follow_up=None)):
            with self.assertRaises(ValueError):
                validate(self.rule | dict(employer_returns=[entry | extra]))
        with self.assertRaisesRegex(ValueError, "duplicate employer evidence"):
            validate(
                self.rule | dict(employer_returns=[entry, entry | dict(employer="Q", statement="F2")])
            )
        with self.assertRaisesRegex(ValueError, "exceed national call"):
            national_run(employer_returns=[entry | dict(month="2027-12")])

    def test_worker_decision_provider_receipt_and_review(self):
        person = linked(
            entry("2027-12", notice="N"),
            entry(
                "2028-01",
                choice="learning",
                hours=0,
                earnings_iqd=0,
                appeal="filed",
                provider="college",
                completed=True,
            ),
            entry(
                "2028-02",
                choice="transferred",
                employer="C",
                task="maintenance",
                appeal="upheld",
                earnings_iqd=900000,
            ),
        )
        provider = dict(provider="college", month="2028-01", places=1, cost_iqd=40000)
        decision = dict(
            resident_id="T",
            filing_source="pay-2028-01",
            outcome_source="pay-2028-02",
            outcome="upheld",
            reviewer="panel",
            reason="hours",
            decision_ref="D",
            correction_ref="C",
        )
        inputs = dict(register=[person], providers=[provider])
        for bad in (
            [],
            [decision | dict(resident_id="other")],
            [decision | dict(correction_ref=None)],
        ):
            with self.assertRaises(ValueError):
                validate(self.rule | inputs | dict(appeal_decisions=bad))
        run = national_run(**inputs, appeal_decisions=[decision])
        self.assertEqual(run["programme_appeal_decisions"], [decision])
        a, b, c = run["programme_linked_residents"]
        self.assertEqual(b["claim_ref"], a["notice"])
        self.assertGreater(b["bridge_iqd"], 0)
        self.assertAlmostEqual(b["closing_iqd"], a["closing_iqd"] + b["bridge_iqd"] + b["dividend_iqd"])
        self.assertEqual(c["bridge_iqd"], 0)
        s = run["programme_transition_support"][12]
        self.assertEqual(s["completed"], 1)
        self.assertAlmostEqual(s["registered_paid_m"], b["bridge_iqd"] / 1.3e9)
        self.assertAlmostEqual(s["training_cost_m"], 40000 / 1.3e9)
        with self.assertRaisesRegex(ValueError, "learning place"):
            national_run(register=[person])
        person["months"][0]["notice"] = None
        with self.assertRaisesRegex(ValueError, "advance notice"):
            national_run(register=[person], providers=[provider])

    def test_holder_and_receipt_bounds(self):
        for change in (
            dict(sale_usd=1),
            dict(spent_usd=1),
            dict(foreign_wage_usd=6e6),
            dict(spent_iqd=1e6),
        ):
            with self.subTest(change), self.assertRaises(ValueError):
                national_run(register=[linked(entry("2027-01", **change))])
        p = linked(entry("2027-01"))
        with self.assertRaisesRegex(ValueError, "duplicate resident"):
            national_run(register=[p, p])

    def test_dated_denominators(self):
        for y, pop in ((2030, 51937208), (2040, 62223211), (2050, 71928750)):
            r = december(self.scenario, y)
            self.assertAlmostEqual(r["people"], pop)
            self.assertAlmostEqual(r["children"] + r["working_age"] + r["older"], pop)
            self.assertAlmostEqual(r["mean_household_iqd"] * r["households_m"] / 1300, r["common_m"])

    def test_incomplete_population_payroll_and_double_counting_fail(self):
        for name, col in (
            ("transition_support", "paid_m"),
            ("transition_support", "closing_reserve_m"),
            ("transition_support", "contribution_m"),
            ("resident_provision", "dividend_m"),
            ("personal_fx", "rate"),
            ("resident_provision", "people"),
            ("worker_roles", "payroll_m"),
            ("regional_provision", "people"),
            ("monthly", "gain_common_m"),
            ("statements", "family_iqd"),
        ):
            row = self.book[name][0]
            altered = self.book | {name: [row | {col: row[col] + 1}, *self.book[name][1:]]}
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit(altered, self.rule, 1300)
        for name in (*LEDGERS, "regional_provision", "necessities"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit(self.book | {name: self.book[name][1:]}, self.rule, 1300)

    def test_no_partial_population_input(self):
        for changes in (
            dict(taper=-1),
            dict(taper=1.1),
            dict(convert_share=True),
            dict(transfer_receipts_m=700),
            dict(fx_sales_m={"2051-01": 30}),
            dict(scope="part"),
            dict(panel=[]),
            dict(people=126000),
        ):
            with self.assertRaises(ValueError):
                validate(self.rule | changes)
