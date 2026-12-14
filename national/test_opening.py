"""Existing provision and optional claims must be independently selectable."""

from unittest import TestCase
from unittest.mock import patch

from engine.opening import RailOrder, headroom
from engine.profiles import run
from model import Data, read_json


class Opening(TestCase):
    def test_no_dependency_on_proposal(self):
        with patch("model.read_json", side_effect=lambda k: self.fail(k) if k == "rail" else read_json(k)):
            empty = Data.independent()
        self.assertEqual(empty.city, Data.independent(supplier={"invalid": 1}).city)
        rail = Data()
        chosen = Data.independent(RailOrder())
        for year, city in empty.city.items():
            self.assertEqual(city["integrated_public_cash_usd"], city["municipal_usd"])
            self.assertGreater(city["unallocated_city_usd"], 0)
            for field in ("citywide_recovered_output_t", "district_freshwater_m3", "city_records_host_kwh"):
                self.assertEqual(city[field], rail.city[year][field])
            for field in ("integrated_public_cash_usd", "rail_annual_grid_gwh", "rail_local_workshop_hours"):
                self.assertAlmostEqual(chosen.city[year][field], rail.city[year][field], delta=.01)
        self.assertGreater(headroom(empty),headroom(chosen))

    def test_delays_cancellation_and_substitution(self):
        delayed = Data.independent(RailOrder(start=2030))
        self.assertEqual(delayed.city[2029]["rail_capital_usd"], 0)
        self.assertGreater(delayed.city[2041]["rail_capital_usd"], 0)
        self.assertGreater(delayed.city[2042]["rail_train_km"], 0)
        cancelled = Data.independent(RailOrder(cancel=2031))
        self.assertGreater(cancelled.city[2030]["rail_capital_usd"], 0)
        self.assertEqual(sum(r["rail_train_km"] for r in cancelled.city.values()), 0)
        self.assertEqual(cancelled.city[2031]["rail_imports_usd"], 0)
        supplier = read_json("rail") | {"annual_grid_gwh": 250}
        alternative = Data.independent(RailOrder(), supplier)
        self.assertEqual(alternative.city[2039]["rail_annual_grid_gwh"], 250)

    def test_optional_claims_reach_monthly_accounts(self):
        base = run(Data.independent())
        # Ordinary capital is already 45% imported. Change only the proposal's share.
        with_rail = run(Data.independent(RailOrder(imported=0.65)))
        self.assertEqual(sum(m["rail_gwh"] for m in base["monthly"]), 0)
        self.assertGreater(with_rail["monthly"][-1]["rail_gwh"], 0)
        self.assertAlmostEqual(base["annual"][0]["reserves"] - with_rail["annual"][0]["reserves"],
                               0.20 * with_rail["annual"][0]["rail"], places=6)
        self.assertAlmostEqual(base["annual"][0]["debt"], with_rail["annual"][0]["debt"])
