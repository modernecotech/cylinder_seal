"""Order-to-cash checks for venture seasons in the joined national model."""

from collections import defaultdict
from copy import deepcopy
import json
from unittest import TestCase

from iraq.audit import verify_ventures
from iraq.life import compare
from iraq.life.catalogue import ATLAS, DATA, FORMATS, PRODUCTS
from iraq.life.ventures import PILOTS, ROUTES, Portfolio, Terms


def total(data, field):
    return sum(r[field + "_usd"] for r in data["programme_ventures"])


class VentureSeasons(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = compare(**json.loads((DATA.parent / "pilots.json").read_bytes()))
        cls.seasons = cls.path["programme_ventures"]
        cls.base = compare()

    def test_register_resolves_live_catalogues(self):
        self.assertEqual(len(ROUTES), 14)
        for key, r in ROUTES.items():
            self.assertEqual(len(set(r["links"])), 3)
            self.assertTrue(set(r["links"]) <= ROUTES.keys() - {key})
            for name, catalogue, col in (
                ("resources", ATLAS, "resource"),
                ("formats", FORMATS, "name"),
                ("parents", PRODUCTS, "name"),
            ):
                self.assertTrue(set(r[name]) <= {v[col] for v in catalogue})
        for key, pilot in PILOTS.items():
            self.assertIn(pilot.market, ROUTES[key]["parents"])
            for product in pilot.products:
                self.assertIn(product.route, ROUTES[key]["links"])

    def test_launch_follows_paid_use_and_competes_for_capacity(self):
        activities = {(r["year"], r["activity"]): r for r in self.path["activities"]}
        slots = defaultdict(int)
        for r in self.seasons:
            prior = activities[r["year"] - 1, r["activity"]]
            self.assertAlmostEqual(r["prior_uses"], 1e6 * prior["resident_uses_m"])
            self.assertAlmostEqual(r["prior_household_usd"], 1e9 * prior["households_bn"])
            if r["trial_usd"]:
                self.assertGreater(r["prior_household_usd"], 0)
            slots[r["year"]] += sum(
                bool(r[k + "_usd"]) for k in ("trial", "research", "development")
            )
        self.assertEqual(max(slots.values()), 2)
        self.assertTrue(any(r["reason"] == "Trial queue" for r in self.seasons))
        for case in (
            compare(ventures={"slots": 0}),
            compare(ventures={"trial_budget": 99999}),
            compare(ventures={}, changes={"attend": 0}),
            compare(ventures={}, policy={"imports": "strict"}),
        ):
            self.assertEqual(total(case, "trial"), 0)
            self.assertEqual(total(case, "exports"), 0)

    def test_river_lines_has_separate_orders_and_one_year_lead(self):
        before = None
        for row in (r for r in self.seasons if r["team"] == "river"):
            if before:
                self.assertAlmostEqual(row["renewed"], before["paid"] * 0.75)
                self.assertEqual(
                    row["products"], before["products"] + bool(before["development_usd"])
                )
            self.assertAlmostEqual(row["paid"] * 3000, row["base_usd"])
            self.assertAlmostEqual(
                row["paid"] * 0.4 * 1800 if row["products"] else 0, row["first_usd"]
            )
            self.assertAlmostEqual(
                row["paid"] * 0.55 * 900 if row["products"] == 2 else 0, row["second_usd"]
            )
            before = row
        self.assertEqual(before["products"], 2)
        self.assertEqual(total(self.path, "development"), 400000)
        self.assertEqual(total(self.path, "reuse"), 80000)
        self.assertGreater(total(compare(ventures={"reuse": False}), "development"), 400000)

    def test_reinvest_and_renew_are_independent(self):
        no_save = compare(ventures={"save": 0})
        no_renew = compare(ventures={"renew": 0})
        self.assertGreater(total(self.path, "exports"), total(no_save, "exports"))
        self.assertGreater(total(no_save, "exports"), total(no_renew, "exports"))
        for case in (no_save, no_renew):
            self.assertEqual(total(case, "development"), 0)
            self.assertEqual(total(case, "research"), 0)
        self.assertTrue(all(r["renewed"] == 0 for r in no_renew["programme_ventures"]))

    def test_no_buyers_still_pay_for_trials_and_support(self):
        failed = compare(ventures={"wins": 0})
        self.assertEqual(total(failed, "exports"), 0)
        self.assertEqual(total(failed, "trial"), 300000)
        self.assertEqual(total(failed, "loss_funding"), 108000)
        self.assertEqual(total(failed, "creator"), 0)
        self.assertEqual(total(failed, "development"), 0)
        self.assertTrue(all(r["status"] == "failed" for r in failed["programme_ventures"][-3:]))
        open_path = compare(ventures={"public_only": True})
        self.assertEqual(total(open_path, "trial"), 300000)
        self.assertEqual(total(open_path, "loss_funding") + total(open_path, "exports"), 0)

    def test_study_spends_savings_without_sales_credit(self):
        without = compare(ventures={"research": False})
        self.assertGreater(total(self.path, "research"), 0)
        self.assertAlmostEqual(total(without, "exports"), total(self.path, "exports"))
        seen = set()
        for r in self.seasons:
            if r["research_usd"]:
                self.assertIn(r["research_route"], ROUTES[r["research_from"]]["links"])
                self.assertGreater(r["second_units"], 0)
                key = (r["year"], r["research_route"])
                self.assertNotIn(key, seen)
                seen.add(key)
        # Research uses scarce capacity and can change subsequent costs.
        # Reconstruct savings independently under each price path.
        for case in (self.path, without):
            retained = sum(total(case, k) for k in ("profit", "loss_funding"))
            outflows = sum(
                total(case, k) for k in ("tax", "creator", "released", "development", "research")
            )
            self.assertAlmostEqual(
                retained - outflows, sum(r["closing_usd"] for r in case["programme_ventures"][-3:])
            )

    def test_no_second_credit_for_displaced_money(self):
        overlap = compare(ventures={"overlap": 100})
        self.assertGreater(total(overlap, "displaced"), 0)
        self.assertEqual(total(overlap, "exports"), 0)
        self.assertTrue(all(not m["venture_exports_m"] for m in overlap["programme_monthly"]))
        self.assertEqual(self.base["trade"], compare(changes={"reachRights": 0})["trade"])

    def test_cash_ledger_creator_income_and_tax(self):
        entries = {
            (r["year"], r["month"], r["item"]): r for r in self.path["programme_transactions"]
        }
        for i, (m, old) in enumerate(
            zip(self.path["programme_monthly"], self.base["programme_monthly"], strict=True)
        ):
            self.assertEqual(m["guarantee_due_m"], old["guarantee_due_m"])
            if m["venture_creator_due_m"] and m["year"] < 2050:
                for label, field, dest in (
                    ("creator income", "venture_creator_due_m", "households"),
                    ("venture export tax", "venture_tax_due_m", "central"),
                ):
                    payment = entries[m["year"] + 1, 1, label]
                    self.assertAlmostEqual(payment["usd_m"], m[field])
                    self.assertEqual(payment["recipient"], dest)
            if m["year"] == 2030 and m["month"] == 12:
                self.assertAlmostEqual(m["exports_m"] - old["exports_m"], m["venture_exports_m"])
                displaced = m["venture_reallocated_m"]
                self.assertGreater(displaced, 0)
                self.assertAlmostEqual(
                    old["other_investment_m"] - m["other_investment_m"], displaced
                )
                self.assertAlmostEqual(
                    m["imports_m"] - old["imports_m"],
                    m["venture_foreign_m"] - displaced * m["machinery_share"],
                )
                self.assertAlmostEqual(
                    old["idle_m"] + displaced * (1 - m["machinery_share"]),
                    m["venture_running_m"] + m["venture_capital_m"] + m["idle_m"],
                )
                self.assertEqual(m["actual_purchases_m"], old["actual_purchases_m"])
                self.assertEqual(m["guarantee_m"], old["guarantee_m"])
                self.assertEqual(
                    self.path["programme_monthly"][:i], self.base["programme_monthly"][:i]
                )

    def test_returns_and_uncollected_orders_do_not_renew(self):
        bad = compare(
            ventures={"teams": ["river"], "returns": 10},
            policy={"default_year": 2030, "collection": 0.5},
        )
        launch = next(r for r in bad["programme_ventures"] if r["trial_usd"])
        self.assertAlmostEqual(launch["returned"], 2.88)
        self.assertAlmostEqual(launch["lost_usd"], launch["received_usd"])
        self.assertGreater(launch["foreign_usd"], 0)
        self.assertEqual(launch["status"], "failed")
        self.assertFalse(any(r["renewed"] for r in bad["programme_ventures"]))

    def test_audit_rejects_tampering_and_bad_terms(self):
        for key in (
            "received_usd",
            "opening_usd",
            "closing_usd",
            "development_usd",
            "paid",
            "research_usd",
        ):
            rows = deepcopy(self.seasons)
            rows[12][key] += 10
            with self.assertRaises(ValueError):
                verify_ventures(rows, self.path["programme_monthly"], Terms())
        with self.assertRaisesRegex(ValueError, "overbooked"):
            verify_ventures(self.seasons, self.path["programme_monthly"], Terms(slots=1))
        damaged = deepcopy(self.seasons)
        next(r for r in damaged if r["first_units"])["first_units"] += 1
        with self.assertRaisesRegex(ValueError, "optional units"):
            verify_ventures(damaged, self.path["programme_monthly"], Terms())
        for bad in (
            dict(teams=[]),
            dict(teams=["river", "river"]),
            dict(teams=["orbit"]),
            dict(wins=51),
            dict(renew=-1),
            dict(trial_budget=float("inf")),
            dict(research=0),
            dict(leads=True),
            dict(slots=1.5),
        ):
            with self.assertRaises(ValueError):
                Terms(**bad)
        with self.assertRaises(ValueError):
            Portfolio({"typo": 0})
