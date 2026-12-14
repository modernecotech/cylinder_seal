"""Check what a fund pays, when it receives returns and how work reaches households."""

import csv
from releases import artifact
import io
import unittest
from copy import deepcopy
from hashlib import sha256
from math import fsum

from . import NETWORK, ROOT, integrated
from .publish import annual


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {
            k: integrated(k, "central")
            for k in ("broad", "purchase", "employees", "levy", "contract", "local")
        }
        cls.rows = {k: list(annual(result)) for k, result in cls.runs.items()}

    def test_reconcile_work_and_task_cash(self):
        reference = self.rows["broad"]
        self.assertEqual(reference[0]["saved_hours"], 0)
        self.assertAlmostEqual(reference[0]["task_reserve"], 40)
        self.assertGreater(reference[1]["public_saved_h"], 0)
        self.assertGreater(reference[1]["private_saved_h"], 0)
        self.assertAlmostEqual(reference[-1]["national_rate"], 0.2404, places=4)
        impaired = list(annual(integrated("broad", "chips")))
        self.assertLess(impaired[-1]["national_rate"], reference[-1]["national_rate"])
        for rows in [*self.rows.values(), impaired]:
            opening = 0
            for r in rows:
                self.assertAlmostEqual(r["task_open"], opening)
                self.assertAlmostEqual(
                    opening + r["seed"] + r["lost_pay"] + r["public_fee"],
                    r["task_cost"]
                    + r["task_reserve"]
                    + r["task_tax"]
                    + r["compensation"]
                    + r["task_return"],
                )
                self.assertLessEqual(r["public_fee"], min(400, 0.65 * r["public_saved_h"] / 1e6))
                self.assertLessEqual(r["task_cost"], 0.75 * (opening + r["seed"]) + 1e-7)
                opening = r["task_reserve"]
                self.assertTrue(0 <= opening <= 1100.000001)
                base = r["base_hours"]
                self.assertAlmostEqual(r["eligible_hours"] / base, 0.9)
                self.assertAlmostEqual((r["public_hours"] + r["private_hours"]) / base, 0.9)
                self.assertAlmostEqual(r["national_rate"], r["task_rate"] * 0.9)
                self.assertAlmostEqual(r["shorter_pay"], r["lost_pay"])
                self.assertAlmostEqual(r["public_free_h"], r["reassigned_h"])
                self.assertAlmostEqual(
                    (r["shorter_h"] + r["reassigned_h"]) / base, r["national_rate"]
                )
                self.assertAlmostEqual(
                    (r["public_saved_h"] + r["private_saved_h"]) / base, r["national_rate"]
                )
                self.assertLessEqual(r["compensation"], r["protection_due"])

    def test_cash_and_claims_follow_different_dates(self):
        for plan in ("purchase", "employees", "levy"):
            result = self.runs[plan]
            title = spent = received = 0
            for i, r in enumerate(self.rows[plan]):
                self.assertAlmostEqual(title, r["share_open"])
                self.assertAlmostEqual(
                    r["trust_payout"], title * (r["dividend"] + r["task_return"])
                )
                self.assertAlmostEqual(r["purchase"], r["public_buy"] + r["employee_buy"])
                price = (
                    1.12 * (r["equity"] + r["task_book"] + r["task_reserve"]) + 4 * r["task_return"]
                )
                self.assertAlmostEqual(r["purchase"], r["bought_share"] * price)
                self.assertLessEqual(r["purchase"], r["bid_budget"] + 1e-7)
                self.assertLessEqual(r["bought_share"], 0.06)
                title += r["bought_share"]
                spent += r["purchase"]
                received += r["trust_payout"]
                self.assertAlmostEqual(r["trust_share"], title)
                self.assertAlmostEqual(r["cumulative_paid"], spent)
                self.assertAlmostEqual(r["cumulative_payout"], received)
                self.assertAlmostEqual(r["trust_equity"], title * r["equity"])
                for firm in result["projects"][i * 7 : i * 7 + 7]:
                    self.assertAlmostEqual(fsum(firm["claims"]), firm["equity"])
                if plan != "employees":
                    self.assertAlmostEqual(r["claims_low"], 0.175 * r["trust_equity"])
                    self.assertAlmostEqual(r["paid_low"], 0.175 * r["trust_payout"])
                wallets = result["wallets"][i * 36 : i * 36 + 36]
                self.assertAlmostEqual(
                    fsum(w.get("equity_buy_m", 0) for w in wallets), r["employee_buy"]
                )
                self.assertAlmostEqual(
                    fsum(w.get("sale_proceeds_m", 0) for w in wallets), r["purchase"]
                )
                for w in wallets:
                    self.assertAlmostEqual(
                        w["opening_m"] + w["income_m"] + w.get("sale_proceeds_m", 0),
                        w["spent_m"] + w["closing_m"] + w.get("equity_buy_m", 0),
                    )
            self.assertTrue(0 < title <= 0.60)
        start = self.rows["purchase"][1]
        self.assertAlmostEqual(start["trust_share"], 0.06)
        self.assertEqual(start["trust_payout"], 0)
        self.assertAlmostEqual(start["purchase"], 73.90, places=2)
        self.assertAlmostEqual(self.rows["purchase"][2]["trust_payout"], 2.12, places=2)

    def test_funding_incidence(self):
        for plan, result in self.runs.items():
            for label, key in (
                ("investor levy", "levy"),
                ("resident equity", "public_buy"),
                ("employee equity", "employee_buy"),
                ("public task service", "public_fee"),
            ):
                self.assertAlmostEqual(
                    fsum(t["usd_m"] for t in result["transactions"] if t["item"] == label),
                    fsum(r[key] for r in self.rows[plan]),
                )
        for r in self.rows["levy"]:
            self.assertAlmostEqual(r["levy"], r["public_buy"])
            self.assertLessEqual(
                r["levy"], 0.25 * (1 - r["share_open"]) * (r["dividend"] + r["task_return"]) + 1e-7
            )
            self.assertAlmostEqual(r["payouts"], r["dividend"] + r["task_return"] - r["levy"])
        for r in self.rows["employees"]:
            self.assertLessEqual(r["employee_buy"], 0.08 * r["wages"] + 1e-7)
            self.assertEqual(r["public_buy"], 0)
        private, public, employees = (self.rows[k][1] for k in ("broad", "purchase", "employees"))
        self.assertAlmostEqual(private["investment"], public["investment"])
        self.assertAlmostEqual(private["low"], public["low"])
        self.assertGreater(public["national_debt"], private["national_debt"])
        self.assertAlmostEqual(employees["low"], private["low"])
        self.assertAlmostEqual(
            employees["low_spent"] + employees["employee_low_usd"], private["low_spent"]
        )

    def test_shock_and_investor_refusal(self):
        shock = list(annual(integrated("purchase", "shock")))
        self.assertGreater(shock[3]["trust_loss"], 0)
        self.assertGreater(shock[3]["losses_low"], 0)
        self.assertEqual(fsum(r["purchase"] for r in shock[3:9]), 0)
        for terms in ({"ask": 0.13}, {"public_m": 0}, {"min_yield": 1}):
            spec = deepcopy(NETWORK)
            spec["policy"]["transfer"].update(terms)
            refused = list(annual(integrated("purchase", "central", spec)))
            self.assertEqual(refused[-1]["trust_share"], 0)
            self.assertEqual(refused[-1]["low"], self.rows["broad"][-1]["low"])

    def test_temporary_contract_buys_no_title(self):
        rows = self.rows["contract"]
        self.assertEqual(rows[0]["resident_seed"], 40)
        self.assertLess(rows[0]["low_spent"], self.rows["broad"][0]["low_spent"])
        for r in rows:
            share = 0.25 if 2028 <= r["year"] <= 2042 else 0
            self.assertEqual(r["trust_equity"] + r["trust_task_assets"], 0)
            self.assertEqual(r["cumulative_paid"], 40)
            self.assertAlmostEqual(share * r["task_return"], r["trust_payout"])
        self.assertGreater(rows[-1]["cumulative_payout"], 0)
        self.assertEqual(rows[15]["cumulative_payout"], rows[-1]["cumulative_payout"])
        short = deepcopy(NETWORK)
        short["policy"]["transfer"]["contract_years"] = 1
        expired = list(annual(integrated("contract", "central", short)))[-1]
        self.assertEqual(expired["cumulative_payout"], 0)

    def test_college_places_precede_orders_and_import_savings(self):
        prior = 0
        for r in self.rows["local"]:
            self.assertEqual(r["prior_places"], prior)
            prior = r["college_places"]
            self.assertAlmostEqual(
                r["software_order"], min(r["gross_task_imports"] * 0.25, r["prior_places"] * 0.004)
            )
            self.assertLessEqual(r["local_software"], r["software_order"])
            self.assertAlmostEqual(r["task_imports"] + r["local_software"], r["gross_task_imports"])
            self.assertAlmostEqual(r["internal"], r["local_software"] + r["local_haul"])
            self.assertAlmostEqual(
                r["final_sales"],
                sum(r[k] for k in ("new_demand", "replaced", "displaced_sales", "exports")),
            )
        self.assertEqual(self.rows["local"][0]["software_order"], 0)
        self.assertGreater(self.rows["local"][1]["local_software"], 0)
        self.assertLess(
            self.rows["local"][1]["local_software"], self.rows["local"][1]["software_order"]
        )
        self.assertEqual(self.rows["levy"][1]["local_software"], 0)
        self.assertNotEqual(self.rows["levy"][1]["reinvest"], self.rows["local"][1]["reinvest"])

    def test_no_equipment_no_financing_from_unrealised_savings(self):
        spec = deepcopy(NETWORK)
        spec["policy"]["seed"] = 0
        for r in annual(integrated("broad", "central", spec)):
            self.assertEqual(
                r["task_cost"] + r["saved_hours"] + r["public_fee"] + r["task_return"], 0
            )
        spec["policy"]["scope"]["public_mix"]["service"] = 1.25
        with self.assertRaisesRegex(ValueError, "sector mix"):
            integrated("broad", "central", spec)

    def test_original_linked_series(self):
        """Project the original six plans onto the columns published at cfcfe91."""
        plans = {"baseline", "linked", "machines", "shared", "protected", "inclusive"}
        for name, columns, expected in (
            (
                "national.csv",
                (
                    "future plan year sales exports imports wages dividend paid_in loan interest "
                    "principal writeoff investment reinvest tax closing equity profit recovered_t "
                    "rejects_t places power water operating_income low middle high gap population "
                    "revenue oil national_debt service_gap arrears jobs grid access stress "
                    "months_unpaid claims_low distributions_low losses_low closures seed task_open "
                    "task_capital task_upkeep task_cost task_power task_water task_imports support "
                    "task_hours saved_hours task_rate lost_pay task_tax protection_due compensation "
                    "task_return provision task_reserve healthy_ha pending_ha degraded_ha loss_ha "
                    "established_ha failed_ha unused_ha maintained backlog participants maintenance "
                    "treatment additional_care subscription savings security free unpaid_care "
                    "care_gap secure_time idle chosen task_return_low internal new_demand replaced "
                    "displaced_sales rival_wages rival_profit rival_tax foreign_haul local_haul "
                    "final_sales trade_change net_income direct_tax payouts paid_low low_spent "
                    "high_spent unmet spending public_works capital services cancelled value_added "
                    "national_imports national_exports total_protection "
                ),
                "3b04ad087bee72b16d2818d5bb9c624da06bbcfdb8287b86575797dff223900f",
            ),
            (
                "network.csv",
                (
                    "future plan year id price orders units domestic exports sales other_suppliers "
                    "stewardship power water sorted_t recovered_t rejects_t places capacity available "
                    "limit automation wages teaching upkeep supplies utilities lease operating "
                    "operating_imports wear expected_profit status stock closing cash equity "
                    "opening_cash debt_open debt loan principal interest paid_in investment reinvest "
                    "profit tax impairment writeoff dividend claims payouts losses imports local_haul "
                    "foreign_haul internal new_demand replaced displaced_sales rival_wages "
                    "rival_profit rival_tax "
                ),
                "47ba3f7d67e2fe61a962e3c5bada5c06c7097da2e88d7e939800eee37ab9bb0a",
            ),
        ):
            with io.StringIO(artifact("development/" + name).decode()) as source:
                stream = io.StringIO()
                writer = csv.DictWriter(
                    stream, columns.split(), lineterminator="\n", extrasaction="ignore"
                )
                writer.writeheader()
                writer.writerows(r for r in csv.DictReader(source) if r["plan"] in plans)
                self.assertEqual(sha256(stream.getvalue().encode()).hexdigest(), expected, name)
