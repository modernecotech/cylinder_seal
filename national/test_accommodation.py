"""Iraq-wide settlement, overnight accommodation and handover controls."""

from unittest import TestCase

from iraq.audit import verify_accommodation
from iraq.life import replay
from iraq.life.accommodation import Accommodation, mutual_room
from iraq.life.settlement import Policy
from test_housing_continuity import plan
from test_supply_response import shock


def stay(**changes):
    return dict(year=2027, month=1, unit="Unit A", household="Applicant A", district="East",
                receipt="Receipt A", kind="lease", iqd=390000, verified=True, consent=True,
                safe=True, utilities=True, additional=True, unmet=True) | changes


def register(*stays, handovers=(), excluded=()):
    return dict(register=dict(stays=list(stays), handovers=list(handovers), excluded=list(excluded)))


def scenario(**changes):
    return dict(places=None, rent_iqd=342789, phased_repairs=True, mutual=False) | changes


class PlacementTests(TestCase):
    def test_eligible_occupied_month_only(self):
        for key in ("safe", "consent", "verified", "unmet", "additional", "utilities"):
            with self.assertRaises(ValueError):
                Accommodation(register(stay(**{key: False})))
        for change in (dict(iqd=-1), dict(iqd=0), dict(iqd=True), dict(kind="construction"),
                       dict(month=13), dict(year=2026), dict(year=2051), dict(unit="  ")):
            with self.assertRaises(ValueError):
                Accommodation(register(stay(**change)))
        with self.assertRaises(ValueError):
            Accommodation(register(stay(), excluded=[" unit  A "]))
        with self.assertRaises(ValueError):
            Accommodation(register(stay())).match((2027, 1), 0, 0, 1)

    def test_no_aliases_duplicates_or_repeated_receipts(self):
        for change in (dict(unit="UNIT   a", household="B", receipt="two"),
                       dict(unit="B", household="applicant a ", receipt="two"),
                       dict(month=2, receipt="RECEIPT A"), dict(month=2, receipt="B", district="west")):
            with self.assertRaises(ValueError):
                Accommodation(register(stay(), stay(**change)))
        book = Accommodation(register(stay(), stay(month=2, receipt="B")))
        self.assertEqual(book.match((2027, 3), 1, 0, 1)["interim_unmet"], 1)

    def test_permanent_handover_stops_support(self):
        handover = dict(year=2027, month=2, household="Applicant A", unit="Unit B")
        for change in (dict(month=2), dict(month=3), dict(unit="UNIT B")):
            with self.assertRaises(ValueError):
                Accommodation(register(stay(**change), handovers=[handover]))
        Accommodation(register(stay(), handovers=[handover]))

    def test_earlier_occupancy_uses_one_paid_repair(self):
        transfer = dict(year=2028, month=12, household="Applicant A", unit="Unit A")
        repair = stay(year=2028, kind="repair", iqd=0)
        for change in (dict(month=12), dict(iqd=1), dict(year=2027), dict(household="B")):
            with self.assertRaises(ValueError):
                Accommodation(register(repair | change, handovers=[transfer]))
        ledger = Accommodation(register(repair, repair | dict(receipt="B", month=2), handovers=[transfer]))
        with self.assertRaises(ValueError):
            ledger.match((2028, 1), 1, 0, 1)
        self.assertEqual(ledger.match((2028, 2), 1, 1, 1)["interim_unmet"], 0)
        self.assertEqual(ledger.match((2028, 2), 1, 1, 1)["interim_iqd"], 0)

    def test_distinct_units_count_against_funded_repairs_even_in_separate_months(self):
        rows = [stay(year=2028, month=i+1, kind="repair", iqd=0, receipt=u, household=u, unit=u)
                for i, u in enumerate(("A", "B"))]
        handovers = [dict(year=2028, month=12, household=u, unit=u) for u in ("A", "B")]
        with self.assertRaises(ValueError):
            Accommodation(register(*rows, handovers=handovers)).match((2028, 1), 2, 1, 1)

    def test_scenario_cannot_supplement_private_claims(self):
        for change in (register(), dict(places=-1), dict(places=1.5), dict(mutual=1),
                       dict(rent_iqd=0), dict(phased_repairs="true")):
            with self.assertRaises(ValueError):
                Accommodation(scenario(**change))
        with self.assertRaises(ValueError):
            Policy(interim_housing=register())

    def test_protected_accounts_never_fund_a_mutual(self):
        row = dict(producer_available_m=20, producer_reserve_m=5, renewal_reserve_m=4,
                   bridge_debt_m=3, retained_release_m=1, senior_unpaid_m=0, issue_open_m=25,
                   tracked_open_m=5, public_retired_m=3, tracked_wages_m=3, family_retired_m=2)
        self.assertEqual(mutual_room(row), 7)
        self.assertEqual(mutual_room(row | dict(wallet_due_m=8)), 3)
        for change in (dict(senior_unpaid_m=1), dict(bridge_principal_arrears_m=1),
                       dict(issue_open_m=1), dict(producer_reserve_m=20)):
            self.assertEqual(mutual_room(row | change), 0)


def run_country(rule=None):
    t = shock(flexible_power=.75, forward_tools=True, housing_plan=plan())
    t["policy"]["continuity_rule"] = "construction"
    t["policy"]["housing_plan"]["offer"]["annual_saving"] = 0
    t["policy"]["industry"]["line_bn"] = 204.78267777926519
    t["policy"]["interim_housing"] = rule
    return replay(**t)


class NationalHousing(TestCase):
    def test_private_receipts_are_paid_once_outside_household_orders(self):
        reference = run_country()["programme_monthly"]
        empty = run_country(register())["programme_monthly"]
        for prev, now in zip(reference, empty, strict=True):
            for k in ("issued_m", "issue_stock_m", "goods_and_services_va_m", "reserves_m", "firm_cash_m"):
                self.assertEqual(prev[k], now[k])
        result = run_country(register(stay(), stay(unit="B", household="B", receipt="B", kind="temporary")))
        months = result["programme_monthly"]
        self.assertEqual(len(months), 288)
        first = months[0]
        self.assertEqual(first["interim_unmet"], 2299998)
        self.assertEqual(sum(m["interim_iqd"] for m in months), 780000)
        self.assertEqual(first["interim_paid_m"], 780000/1300/1e6)
        for k in ("issued_m", "guarantee_m", "reserves_m", "private_use_m"):
            self.assertEqual(first[k], reference[0][k])
        for k in ("issue_stock_m", "firm_cash_m", "public_use_m", "goods_and_services_va_m"):
            self.assertAlmostEqual(first[k]-reference[0][k], first["interim_paid_m"])
        self.assertNotIn("Applicant A", str(first))

    def test_full_country_audit_detects_bad_funding_and_handover(self):
        rule = scenario(mutual=True)
        result = run_country(rule)
        months = result["programme_monthly"]
        self.assertEqual(months[0]["interim_reused_m"], 0)
        self.assertGreater(sum(m["interim_reused_m"] for m in months), 0)
        self.assertTrue(all(m["interim_unmet"] == 0 for m in months))
        self.assertTrue(all(m["early_repairs"] == 0 for m in months if m["month"] == 12 or m["year"] == 2027))
        self.assertGreater(months[12]["early_repairs"], 0)
        self.assertEqual(months[-1]["interim_paid_m"], 0)
        years = [(y, {a["id"]: a for a in result["construction"] if a["year"] == y["year"]},
                  None, [u for u in result["uses"] if u["year"] == y["year"]]) for y in result["national"]]
        def audit(rows):
            verify_accommodation(years, rows, result["programme_annual"], Accommodation(rule), 1300)
        audit(months)
        for key in ("interim_unmet", "interim_paid_m", "interim_reused_m", "early_repairs",
                    "interim_use_m", "interim_gap", "total_issue_m"):
            with self.assertRaises(ValueError):
                audit([months[0] | {key: months[0][key]+1}, *months[1:]])
