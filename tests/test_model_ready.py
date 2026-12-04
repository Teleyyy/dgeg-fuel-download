import unittest

import pandas as pd

from build_model_ready import build_model_ready


class ModelReadyTests(unittest.TestCase):
    def setUp(self):
        self.panel = pd.DataFrame(
            [
                ("2026-11-07", "A", "diesel_regular", 1.80),
                ("2026-11-01", "A", "diesel_regular", 1.50),
                ("2026-11-03", "A", "diesel_regular", 1.70),
                ("2026-11-04", "A", "diesel_regular", 1.80),
                ("2026-11-05", "A", "diesel_regular", 1.80),
                ("2026-11-06", "A", "diesel_regular", None),
                ("2026-11-03", "B", "diesel_regular", 2.00),
                ("2026-11-03", "C", "diesel_regular", None),
                ("2026-11-03", "A", "gasoline_95", 1.90),
            ],
            columns=["snapshot_date", "station_id", "fuel_type", "price_eur"],
        )
        self.panel["station_fuel_id"] = self.panel["station_id"] + "_" + self.panel["fuel_type"]
        self.panel["station_name"] = self.panel["station_id"]
        self.panel["brand"] = "Example"
        self.panel["municipality"] = "Example municipality"
        self.panel["district"] = "Example district"
        self.panel["latitude"] = 0.0
        self.panel["longitude"] = 0.0
        self.panel["price_update_ts"] = self.panel["snapshot_date"]
        self.result = build_model_ready(self.panel).set_index(
            ["station_id", "fuel_type", "snapshot_date"]
        )

    def row(self, day, station="A", fuel="diesel_regular"):
        return self.result.loc[station, fuel, pd.Timestamp(f"2026-11-{day:02d}")]

    def test_daily_lag_requires_adjacent_dates_and_two_prices(self):
        for day in (1, 3, 6, 7):
            self.assertTrue(pd.isna(self.row(day)["price_change_1d"]))
            self.assertTrue(pd.isna(self.row(day)["changed_price_today"]))
        self.assertAlmostEqual(self.row(4)["price_change_1d"], 0.10)
        self.assertEqual(self.row(4)["changed_price_today"], 1)
        self.assertEqual(self.row(5)["price_change_1d"], 0)
        self.assertEqual(self.row(5)["changed_price_today"], 0)
        self.assertTrue(pd.isna(self.row(3, fuel="gasoline_95")["price_lag_1"]))

    def test_leave_one_out_uses_only_valid_prices(self):
        self.assertEqual(self.row(3)["municipality_fuel_day_station_count"], 3)
        self.assertAlmostEqual(self.row(3)["municipality_fuel_day_mean_other"], 2.00)
        self.assertAlmostEqual(self.row(3, station="B")["municipality_fuel_day_mean_other"], 1.70)
        self.assertTrue(pd.isna(self.row(3, station="C")["municipality_fuel_day_mean_other"]))
        self.assertTrue(pd.isna(self.row(4)["municipality_fuel_day_mean_other"]))
