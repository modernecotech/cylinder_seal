"""Test assumptions and accounting separately from fidelity to supplied examples."""

import csv
import json
import unittest
from math import isclose

from iraq.life import compare, trajectory
from iraq.life.catalogue import DATA, PATHS, PRODUCTS, settings
from iraq.life.publish import TESTS


def run_case(path="fall1", *, changes=None, products=None, plants=None):
    return list(trajectory(settings(path, changes=changes), products or [], plants))


EXAMPLE = json.loads((DATA.parent / "example.json").read_bytes())
TRIAL = EXAMPLE["plants"][0]
OFFER = EXAMPLE["proposals"][0]


class NationalLife(unittest.TestCase):
    def test_full_reference_table(self):
        integer = {
            "births_proxy",
            "deaths_proxy",
            "adequate_homes_stock",
            "new_homes_completed_cumulative",
            "remaining_gap",
            "school_buildings_added_cumulative",
        }
        with (DATA / "Iraq_Population_Scenarios.csv").open(
            encoding="utf-8-sig", newline=""
        ) as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(250, len(rows))
        self.assertEqual({p["label"] for p in PATHS.values()}, {x["case"] for x in rows})
        for key, params in PATHS.items():
            records = [x for x in rows if x["case"] == params["label"]]
            p = settings(key)
            for (y, *_), record in zip(trajectory(p, []), records, strict=True):
                with self.subTest(case=key, year=y["year"]):
                    self.assertEqual(
                        record["mode"], "illustrative flows" if p.flow else "interpolated endpoint"
                    )
                    for field, rate in (
                        ("annual_birth_count_change_pct", p.birthChange),
                        ("annual_death_count_change_pct", p.deathChange),
                    ):
                        if p.flow:
                            self.assertAlmostEqual(float(record[field]), rate, delta=1e-6)
                        else:
                            self.assertEqual(record[field], "")
                    self.assertEqual(
                        record["school_target_tracks_births"], "yes" if p.resize else "no"
                    )
                    for field, v in list(record.items())[6:]:
                        if not v:
                            self.assertIsNone(y[field])
                        else:
                            self.assertAlmostEqual(
                                float(v),
                                y[field],
                                delta=0.50000001 if field in integer else 1e-6,
                                msg=field,
                            )
                    self.assertEqual(int(record["year"]), y["year"])

    def test_published_grid_conserves_physical_and_external_stocks(self):
        for key in PATHS:
            for test, (_, changes) in TESTS.items():
                with self.subTest(path=key, condition=test):
                    prev = None
                    for y, assets, trade, uses, activities, options, _ in trajectory(
                        settings(key, changes=changes), []
                    ):
                        self.assertEqual(
                            (32, 60, 15, 14, 75),
                            tuple(map(len, (assets, trade, uses, activities, options))),
                        )
                        self.assertTrue(all(o["raw_exports_bn"] == 0 for o in options))
                        self.assertEqual(y["local_input_saving_bn"], 0)
                        self.assertTrue(
                            all(
                                0 <= v["sold_bn"] <= min(v["capacity_bn"], v["demand_bn"]) + 1e-7
                                for v in trade.values()
                            )
                        )
                        self.assertTrue(
                            all(
                                0 <= v["operational"] <= v["cumulative"] + 1e-7
                                for v in assets.values()
                            )
                        )
                        self.assertLessEqual(
                            y["visitor_bn"], trade["Tourism & hospitality"]["sold_bn"] * 0.12 + 1e-8
                        )
                        self.assertAlmostEqual(
                            sum(x["per_person_usd"] for x in uses),
                            y["annual_combined_use_per_resident_usd"],
                        )
                        if y["factory_limit_bn"] is not None:
                            self.assertLessEqual(
                                sum(
                                    trade[p["name"]]["sold_bn"]
                                    for p in PRODUCTS
                                    if p.get("factory")
                                ),
                                y["factory_limit_bn"] + 1e-7,
                            )
                        if prev:
                            self.assertAlmostEqual(
                                prev["closing_fx_bn"] + y["trade_bn"],
                                y["closing_fx_bn"],
                                delta=1e-7,
                            )
                            self.assertAlmostEqual(
                                prev["adequate_homes_stock"]
                                + assets["homes"]["ready"]
                                + assets["repairs"]["ready"]
                                - y["retired_homes"],
                                y["adequate_homes_stock"],
                            )
                            if y["births_proxy"] is not None:
                                self.assertAlmostEqual(
                                    (y["residents_m"] - prev["residents_m"]) * 1e6,
                                    y["births_proxy"] - y["deaths_proxy"] + y["net_migration"],
                                )
                        self.assertGreaterEqual(y["closing_fx_bn"], 0)
                        prev = y
                    self.assertEqual(y["year"], 2050)
                    if test == "oil":
                        self.assertEqual(2027, y["first_shortfall"])

    def test_household_formation_changes_demand_with_the_same_people(self):
        small, large = (run_case(path)[-1][0] for path in ("smaller", "larger"))
        self.assertEqual(small["residents_m"], large["residents_m"])
        self.assertGreater(
            small["new_homes_completed_cumulative"], large["new_homes_completed_cumulative"]
        )
        no_build = run_case(changes={"buildShare": 0})[-1][0]
        self.assertEqual(no_build["restored_homes"] + no_build["new_homes_completed_cumulative"], 0)
        self.assertGreater(no_build["remaining_gap"], 0)

    def test_buildings_are_not_capacity_without_staff(self):
        (full, works, *_), (unfilled, limited, *_) = [
            run_case(changes=TESTS[k][1])[-1] for k in ("linked", "staff")
        ]
        self.assertGreater(full["blocked_by_space_bn"], 0)
        self.assertGreater(unfilled["operations_gap_bn"], 0)
        for k, asset in limited.items():
            fraction = 1 if k in ("homes", "repairs", "upgrades") else 0.7
            self.assertAlmostEqual(asset["operational"], asset["cumulative"] * fraction)
            self.assertAlmostEqual(
                asset["uncovered_bn"], asset["operating_screen_bn"] * (1 - fraction)
            )
        self.assertAlmostEqual(works["schools"]["cumulative"], limited["schools"]["cumulative"])
        self.assertGreater(works["schools"]["operational"], limited["schools"]["operational"])
        self.assertGreater(
            full["annual_combined_use_per_resident_usd"],
            unfilled["annual_combined_use_per_resident_usd"],
        )
        self.assertLess(works["schools"]["cumulative"], run_case()[-1][1]["schools"]["cumulative"])
        inactive = run_case(changes={"operatingCoverage": 0, "outputPerMetre": 2500})[-1][0]
        self.assertEqual(
            inactive["domestic_leisure_bn"]
            + inactive["licences_bn"]
            + inactive["factory_limit_bn"],
            0,
        )

    def test_buyer_discovery_and_competition_for_investment(self):
        baseline = run_case()
        extended = run_case(products=[OFFER])
        denied = run_case(products=[OFFER | {"qualified": False}])
        for (base, *_), (y, _, flows, *_), (excluded, *_) in zip(
            baseline, extended, denied, strict=True
        ):
            self.assertEqual(base, excluded)
            product = list(flows.values())[-1]
            if y["year"] < OFFER["discovery"]:
                self.assertEqual(0, product["investment_bn"] + product["sold_bn"])
                self.assertEqual(y, base)
        self.assertGreater(product["sold_bn"], 0)
        self.assertGreater(product["repeat_bn"], 0)
        self.assertEqual(
            baseline[-1][0], run_case(changes={"sales": 0, "plus": 0, "gdp": 2000})[-1][0]
        )
        self.assertEqual(run_case(changes={"orders": 0})[-1][0]["exports_bn"], 0)

    def test_input_contract_competes_once_and_requires_replacement(self):
        path = run_case(plants=[TRIAL])
        self.assertEqual(0.01, path[3][-1][0]["plant_paid_bn"])
        self.assertEqual(0, path[4][-1][0]["used_lots"])
        y, *_, (r,) = path[5]
        self.assertEqual(r["used_lots"], 80000)
        self.assertAlmostEqual(r["use_lots"] + r["asset_lots"] + r["export_lots"], r["used_lots"])
        self.assertAlmostEqual(y["local_input_saving_bn"], 0.0752)
        self.assertAlmostEqual(y["foreign_returns_bn"], 0.0138)
        self.assertAlmostEqual(
            y["closing_fx_bn"], path[4][0]["closing_fx_bn"] + y["trade_bn"] - 0.0138
        )
        self.assertEqual(0.01, path[15][-1][0]["plant_paid_bn"])
        self.assertEqual(0, path[15][-1][0]["used_lots"])
        for bad in (
            {"qualified": False},
            {"supply_after_reserve": 0},
            {"yield_fraction": 0},
            {"local": 10000},
        ):
            self.assertEqual(run_case(plants=[TRIAL | bad])[-1][0], run_case()[-1][0])
        unfunded = run_case(changes={"tooling": 0}, plants=[TRIAL])
        self.assertEqual("unfunded", unfunded[5][-1][0]["status"])

    def test_same_input_bill_cannot_be_replaced_twice(self):
        from iraq.life.resources import INDEX

        parent = INDEX[TRIAL["resource"]]["existing_export_parent"]
        alternative = next(
            k
            for k, v in INDEX.items()
            if k != TRIAL["resource"] and v["existing_export_parent"] == parent
        )
        contracts = [
            TRIAL
            | dict(resource=name, offers={"use": 1300}, capacity=1e10, supply_after_reserve=1e10)
            for name in ("Limestone", alternative)
        ]
        y, _, _, _, _, atlas, trials = run_case(plants=contracts)[5]
        bill = next(a["use_exposure_bn"] for a in atlas if a["parent"] == parent)
        self.assertGreater(bill, 0)
        self.assertAlmostEqual(sum(t["avoided_bn"] for t in trials), bill)
        self.assertGreaterEqual(y["use_imports_bn"], 0)

    def test_programme_uses_same_demography_and_independent_budget(self):
        case = compare(**EXAMPLE)
        self.assertEqual(288, len(case["programme_monthly"]))
        for y, m in zip(case["national"][1:], case["programme_annual"], strict=True):
            self.assertAlmostEqual(y["residents_m"] * 1e6, m["population"], delta=1e-5)
            self.assertAlmostEqual(
                m["population"], m["children"] + m["working_age"] + m["older"], delta=1e-5
            )
            self.assertAlmostEqual(m["household_size"], y["household_size"])
            self.assertAlmostEqual(m["births"], y["births_proxy"])
        self.assertGreater(case["programme_annual"][-1]["service_target_m"], 0)
        self.assertFalse(isclose(m["population"], 73.77e6))
        self.assertIsNone(m["joint_access"])

    def test_unknown_inputs_fail_closed(self):
        for changes in (
            {"births": 0},
            {"birthChange": float("nan")},
            {"delay": 0.25},
            {"open": True},
            {"access": 0.1},
        ):
            with self.assertRaises(ValueError):
                settings(changes=changes)
        for args in (
            dict(products=[OFFER, OFFER]),
            dict(products=[OFFER | {"pool": -1}]),
            dict(plants=[TRIAL, TRIAL]),
            dict(plants=[TRIAL | {"resource": "unverified"}]),
            dict(plants={}),
        ):
            with self.assertRaises(ValueError):
                run_case(**args)
