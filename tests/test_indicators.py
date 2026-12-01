"""Indicators written inside the buttons of the MATLAB app (App_1_VWBA_Tools).

Those callbacks cannot be run outside the app, so the expected values are worked
out by hand from their code. Also covers series reading and the figure.
"""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from app.core import indicators, plots, timeseries
from app.core.indicators import agricultural, conservation, demand, infrastructure, wash
from app.core.methods import method_a1

DATES = np.array(["2001-01-01", "2001-07-01", "2002-01-01", "2002-07-01"], dtype="datetime64[D]")
RAIN = np.array([60.0, 0.0, 40.0, 80.0])


class Demand(unittest.TestCase):
    def test_wcn(self):
        self.assertAlmostEqual(demand.wcn1_reduced_withdrawal(10, 365), 315360)
        self.assertAlmostEqual(demand.wcn2_use_efficiency(15, 5, 10), 8640)
        self.assertAlmostEqual(demand.wcn3_non_revenue_water(15, 5, 10), 8640)
        self.assertAlmostEqual(demand.wcn4_irrigation_efficiency(15, 5, 10, 0.25), 6480)
        self.assertAlmostEqual(demand.wcn5_land_cover_restoration(900, 700, 3), 6000)
        self.assertAlmostEqual(demand.wcn5_land_cover_restoration(900, 700, 3, 50), 300000)

    def test_wcn5_forest_limit(self):
        # An affected area larger than the forest leaves no forest
        everything = demand.wcn5_et_with(DATES, RAIN, 1e9, 5e6, 1e7)
        self.assertAlmostEqual(everything, demand.wcn5_et_without(DATES, RAIN, 0, 1e7))


class Infrastructure(unittest.TestCase):
    def test_ggi(self):
        self.assertAlmostEqual(infrastructure.ggi1_volume_captured(800, 2, 0.5, 0.9), 7200)
        self.assertAlmostEqual(infrastructure.ggi2_volume_treated(1000, [0.2, 0.4]), 300)
        self.assertAlmostEqual(infrastructure.ggi3_volume_provided(100, 20, 365), 730)
        self.assertAlmostEqual(infrastructure.ggi4_habitat_flow(5, 15, 10), 8640)
        self.assertAlmostEqual(infrastructure.ggi5_inundation(2, 0.5, 1.5, 3), -60000)
        self.assertAlmostEqual(infrastructure.ggi6_volume_improved(50000, 30, 100, 2, 4), 7500)
        # supply 32000 m3, potential 3000 m3, minus 0.05 and 200
        self.assertAlmostEqual(
            infrastructure.ggi7_recharge(800, 5, 0.8, 50, 200, 1000, 3), 2799.95)

    def test_wash(self):
        self.assertAlmostEqual(wash.wash_volume_provided(100, 20, 365), 730)
        self.assertAlmostEqual(wash.wash_volume_treated(1000, [1.0, 0.0]), 500)

    def test_fraction_checks(self):
        for bad in ([1.2], [-0.1], [0.5, np.nan], [np.nan, np.nan], []):
            with self.assertRaises(ValueError):
                infrastructure.ggi2_volume_treated(1000, bad)


class SeriesBased(unittest.TestCase):
    def test_annual_mean(self):
        self.assertAlmostEqual(timeseries.mean_annual_total(DATES, RAIN), 90)

    def test_ap1_and_cr(self):
        area = 2e6
        runoff = {cn: method_a1(RAIN, cn) for cn in (90, 70)}
        expected = ((runoff[90].sum() - runoff[70].sum()) / 2) / 1000 * area
        self.assertAlmostEqual(
            agricultural.ap1_reduced_runoff(DATES, RAIN, 90, 70, area), expected, places=6)
        self.assertAlmostEqual(
            conservation.cr_avoided_runoff(DATES, RAIN, 90, 70, area), expected, places=6)

    def test_ap2(self):
        # CO2e in ton -> kg, root zone dry weight from area, depth and bulk density
        area_m2, depth, density = 10 * 1e4, 0.15, 1300
        expected = 4 * ((50 * 1000 / 3.67) / (area_m2 * depth * density)) * 3 * depth * area_m2
        self.assertAlmostEqual(
            agricultural.ap2_volume_captured(150, 100, 3, depth, 10, 4, density), expected)

    def test_indicator_list(self):
        self.assertEqual(len(indicators.INDICATORS), 20)

    def test_read_series(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P.csv"
            path.write_text("Year,Month,day,Precipitation (mm)\n2001,1,1,5\n2001,1,2,-3\n2001,1,3,NaN\n")
            series = timeseries.read_time_series(path)
            np.testing.assert_array_equal(series.values, [5, 0, 0])
            self.assertEqual(series.warnings, [
                "P: 1 of 3 days have no value; they are counted as zero.",
                "P: 1 of 3 days have a negative value; they are counted as zero."])
            timeseries.write_time_series(path, series.dates, series.values, "Precipitation (mm)")
            np.testing.assert_array_equal(timeseries.read_time_series(path).values, series.values)
            path.write_text("a,b\n1,2\n")
            with self.assertRaises(ValueError):
                timeseries.read_time_series(path)


class Seasonal(unittest.TestCase):
    def test_benefits_are_annual_means(self):
        dry = np.full(4, -1.0)
        zero, one = np.zeros(4), np.ones(4)
        recharge, storage, _ = conservation.seasonal_benefits(
            zero, one, zero, zero, dry, 0, 1000, years=2)
        self.assertAlmostEqual(recharge, 2)       # 4 days x 1 m3 over 2 years
        self.assertAlmostEqual(storage, 2)


class Figure(unittest.TestCase):
    def test_seasonal_figure(self):
        dates = np.arange("2001-01-01", "2005-01-01", dtype="datetime64[D]")
        rng = np.random.default_rng(1)
        rain = rng.gamma(0.5, 8, dates.size)
        et = np.full(dates.size, 2.0)
        result = conservation.cr_seasonal_analysis(
            dates, rain, et, rain * 0.15, 80, 65, 150, 100, 50, 20, 1e7)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "SPI.png"
            plots.save_seasonal_figure(path, result)
            self.assertGreater(path.stat().st_size, 10000)


if __name__ == "__main__":
    unittest.main()
