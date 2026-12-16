"""Falsification and conservation tests for the physical thought experiment."""

from math import nan
import unittest

from iraq.possibilities import DESIGN, comparisons, run


class Possibilities(unittest.TestCase):
    def test_direct_work_can_fit_while_total_work_fails(self):
        row = run(condition="direct20")[-1]
        self.assertAlmostEqual(row["domestic"], 0.2)
        self.assertGreater(row["required"], 0.2)
        self.assertLess(row["hours_margin"], 0)
        self.assertGreater(row["net"], 0)

    def test_more_exports_can_buy_resilience_at_a_time_cost(self):
        all_orders = run()[-1]
        enough = run(trade="renew")[-1]
        self.assertGreater(all_orders["net"], enough["net"])
        self.assertGreater(all_orders["closing_fx"], enough["closing_fx"])
        self.assertLess(all_orders["released"], enough["released"])
        self.assertAlmostEqual(all_orders["accepted"], enough["accepted"])
        self.assertLess(enough["required"], 0.2)
        self.assertGreater(all_orders["required"], 0.2)
        # This reversal must disappear if the offers fail the incumbent test.
        for trade in ("expand", "renew"):
            self.assertEqual(run(condition="rival", trade=trade)[-1]["net"], 0)

    def test_no_exports_can_look_good_before_the_buffer_runs_out(self):
        start, *_, end = run(trade="none")
        self.assertLess(start["required"], 0.2)
        self.assertAlmostEqual(start["accepted"], end["accepted"])
        self.assertAlmostEqual(end["active"], 0)
        self.assertAlmostEqual(end["required"], 1)
        self.assertEqual(end["returns"], 0)
        self.assertEqual(end["closing_fx"], 0)
        self.assertEqual(run(condition="manual")[0]["required"], 1)

    def test_earned_currency_can_expand_learning_or_stay_in_the_reserve(self):
        hold = run()
        learn = run(trade="learn")
        self.assertAlmostEqual(hold[-1]["gross"], learn[-1]["gross"])
        self.assertGreater(hold[-1]["closing_fx"], learn[-1]["closing_fx"])
        self.assertGreater(learn[-1]["studio_places"], 0)
        self.assertGreater(learn[-1]["required"], hold[-1]["required"])
        self.assertAlmostEqual(
            hold[-1]["closing_fx"] - learn[-1]["closing_fx"], sum(y["studio_cost"] for y in learn)
        )
        self.assertFalse(any(y["studio_places"] for y in run(trade="learn", condition="rival")))
        first = next(i for i, y in enumerate(learn) if y["studio_cost"] > 0)
        self.assertEqual(learn[first]["studio_places"], 0)
        self.assertGreater(learn[first + 1]["studio_places"], 0)
        self.assertAlmostEqual(learn[first + 6]["studio_retired"], learn[first]["studio_cost"])

    def test_same_productivity_different_rights(self):
        paths = [run(subscription=k) for k in DESIGN["subscriptions"]]
        self.assertEqual(len({s[0]["resident"] for s in paths}), 1)
        for rows in zip(*paths):
            for key in ("required", "gross", "closing_fx", "active", "accepted", "net", "built"):
                self.assertEqual(len({round(r[key], 7) for r in rows}), 1, key)
        private, mixed, members, common = [s[-1] for s in paths]
        self.assertLess(private["worst"], mixed["worst"])
        self.assertLess(mixed["worst"], common["worst"])
        self.assertGreater(members["member"], common["member"])
        self.assertLess(members["unconditional"], common["unconditional"])
        self.assertAlmostEqual(common["resident"], 1 - 0.8 * 0.92**24)
        self.assertAlmostEqual(common["accepted"], common["people"])
        self.assertLess(common["worst"], 1)
        self.assertGreater(common["unused"], 0)
        # The apparent distribution ranking can disappear if every excess
        # claim can be redirected voluntarily and without cost.
        self.assertAlmostEqual(private["best_floor"], common["best_floor"])
        self.assertAlmostEqual(common["best_floor"], 1)

    def test_entitlement_has_a_cost_and_cannot_make_goods(self):
        default = run()[-1]
        pooled = run(priority=1)[-1]
        self.assertEqual(pooled["required"], default["required"])
        self.assertEqual(pooled["closing_fx"], default["closing_fx"])
        self.assertAlmostEqual(pooled["worst"], 1)
        self.assertEqual(pooled["returns"], 0)
        self.assertGreater(pooled["wage_reduction"], default["wage_reduction"])
        for shock in ("quality", "land"):
            row = run(condition=shock, priority=1)[-1]
            self.assertLess(row["unconditional"], 1)
            self.assertGreater(row["shortage"], 0)
            self.assertLess(row["best_floor"], 1)
        unknown = run(condition="unknown", priority=1)[-1]
        for key in ("worst", "unconditional", "released_with_access", "shortage"):
            self.assertIsNone(unknown[key])

    def test_unused_hours_do_not_identify_freedom(self):
        shared = run(schedule="share")[-1]
        layoffs = run(schedule="concentrate")[-1]
        self.assertAlmostEqual(shared["required"], layoffs["required"])
        self.assertAlmostEqual(shared["wages"], layoffs["wages"])
        self.assertEqual(shared["without_shift"], 0)
        self.assertGreater(layoffs["without_shift"], 0)
        self.assertLess(layoffs["access"], shared["access"])
        self.assertGreater(layoffs["released"], layoffs["released_with_access"])
        covered = run(schedule="concentrate", priority=1)[-1]
        self.assertAlmostEqual(covered["unconditional"], 1)

    def test_eligibility_discovery_lead_time_and_repeats(self):
        proposal = DESIGN["markets"][0] | dict(discovered=4, lead=2, renewal=1)
        years = run(markets=[proposal], changes={"opening_fx": 500})
        self.assertFalse(years[2]["orders"])
        self.assertGreater(years[3]["pilots"], 0)
        self.assertEqual(years[4]["gross"], 0)
        self.assertGreater(years[5]["gross"], 0)
        self.assertEqual(years[5]["orders"][0]["repeat"], 0)
        self.assertEqual(years[6]["orders"][0]["repeat"], years[5]["orders"][0]["sold"])
        for change in (
            dict(qualified=False),
            dict(new_orders=0),
            dict(rival=1),
            dict(foreign_inputs=4),
        ):
            path = run(markets=[proposal | change])
            self.assertEqual(sum(r["gross"] for r in path), 0)
            if change.get("qualified") is False:
                self.assertGreater(sum(r["pilots"] for r in path), 0)

    def test_discovery_can_preserve_domestic_technology_or_waste_a_pilot(self):
        static = run(trade="opening")
        discover = run()
        self.assertEqual(static[:2], discover[:2])
        self.assertGreater(discover[-1]["active"], static[-1]["active"])
        self.assertLess(discover[-1]["required"], static[-1]["required"])
        a, b = DESIGN["markets"]
        failed = run(markets=[a, b | {"qualified": False}])
        self.assertLess(failed[2]["closing_fx"], static[2]["closing_fx"])
        self.assertEqual(failed[-1]["active"], static[-1]["active"])

    def test_new_markets_have_no_quota_and_share_real_resources(self):
        one = DESIGN["markets"][0] | dict(capacity=5, buyer_id="first", evidence="order list A")
        alias = one | dict(destination="new")
        added = alias | dict(buyer_id="second", evidence="order list B")
        a = run(markets=[one], changes={"opening_fx": 500})[-1]
        self.assertEqual(run(markets=[one, alias], changes={"opening_fx": 500})[-1], a)
        b = run(markets=[one, added], changes={"opening_fx": 500})[-1]
        self.assertAlmostEqual(b["gross"], 2 * a["gross"])
        tight = run(
            markets=[one, added], changes={"resource_per_person": 1.025, "opening_fx": 500}
        )[-1]
        self.assertAlmostEqual(tight["gross"], a["gross"])
        self.assertAlmostEqual(tight["orders"][1]["sold"], 0)
        self.assertEqual(tight["orders"][1]["status"], "renewable input")

    def test_every_path_reconciles_without_credit_or_overlapping_claims(self):
        count = 0
        for case in comparisons():
            previous = None
            for y in case["years"]:
                count += 1
                self.assertGreaterEqual(y["closing_fx"], 0)
                self.assertLessEqual(y["resource_used"], y["resource_limit"] + 1e-8)
                self.assertAlmostEqual(
                    y["opening_fx"] + y["net"],
                    y["closing_fx"] + y["upkeep"] + y["investment"] + y["studio_cost"],
                )
                self.assertLessEqual(
                    y["inputs"]
                    + y["support"]
                    + y["pilots"]
                    + y["upkeep"]
                    + y["investment"]
                    + y["studio_cost"],
                    y["opening_fx"] + 1e-8,
                )
                self.assertLessEqual(y["studio_places"], y["studio_capacity"])
                self.assertAlmostEqual(
                    y["investment"],
                    sum(y[k + "_subscription"] for k in ("member", "private", "resident")),
                )
                self.assertAlmostEqual(y["plant"] - y["retired"] + y["built"], y["closing_plant"])
                self.assertAlmostEqual(
                    y["domestic"] + y["external_work"] + y["studio_work"] + y["released"], 1
                )
                if previous:
                    self.assertAlmostEqual(y["plant"], previous["closing_plant"])
                    self.assertAlmostEqual(y["opening_fx"], previous["closing_fx"])
                if y["accepted"] is not None:
                    self.assertAlmostEqual(
                        y["accepted"], y["wages"] + y["returns"] + y["people"] * y["direct"]
                    )
                    self.assertAlmostEqual(y["accepted"], y["unused"] + y["access"] * y["people"])
                    self.assertLessEqual(y["released_with_access"], y["released"] + 1e-8)
                for order in y["orders"]:
                    self.assertAlmostEqual(order["sold"], order["new"] + order["repeat"])
                    self.assertLessEqual(order["sold"], order["demand"] + 1e-8)
                previous = y
        self.assertEqual(count, 1080 * 25)

    def test_rejects_bad_terms(self):
        offer = DESIGN["markets"][0]
        for options in (
            dict(priority=1.1),
            dict(markets=[offer, offer]),
            dict(markets=[offer | {"lead": 0}]),
            dict(changes={"kit_fx": nan}),
            dict(changes={"opening_fx": -1}),
            dict(changes={"goal": 1}),
            dict(markets=[offer | {"qualified": None}]),
        ):
            with self.assertRaises(ValueError):
                run(**options)
