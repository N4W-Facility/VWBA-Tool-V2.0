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
        self.assertAlmostEqual(demand.wcn5_land_cover_restoration(900, 700, 3, 0.5), 3000)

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
        # A-11: with project - baseline. 2 ha from 0.5 m to 1.5 m, 3 times a year: +60000 m3
        self.assertAlmostEqual(infrastructure.ggi5_inundation(2, 0.5, 3, 2, 1.5, 3), 60000)
        # Reconnected floodplain: 0 inundations before; 10 ha x 0.4 m x 2 after
        self.assertAlmostEqual(infrastructure.ggi5_inundation(10, 0.4, 0, 10, 0.4, 2), 80000)
        # Each condition with its own area: 300 ha x 0.5 x 2 - 50 ha x 0.2 x 1
        self.assertAlmostEqual(infrastructure.ggi5_inundation(50, 0.2, 1, 300, 0.5, 2), 2_900_000)
        self.assertAlmostEqual(infrastructure.ggi6_volume_improved(50000, 30, 100, 2, 4), 7500)
        # supply 32000 m3, potential 3000 m3; evaporation 50 mm over 0.2 ha = 100 m3; withdrawal 200
        recharge = {"annual_rain_mm": 800, "catchment_area_ha": 5, "runoff_coefficient": 0.8,
                    "evaporation_mm": 50, "withdrawal_m3": 200, "storage_capacity_m3": 1000,
                    "times_filled": 3, "water_surface_ha": 0.2}
        self.assertAlmostEqual(infrastructure.ggi7_recharge(**recharge), 2700)

    def test_ggi_appendix_methods(self):
        """Estimation options of the appendices that MATLAB did not have."""
        ggi = infrastructure
        # A-5: waterbody 10 ha x 1.5 m with project - 8 ha x 1 m before; sediment removed
        self.assertAlmostEqual(ggi.ggi1_volume_captured(
            method="waterbody", area_without_ha=8, depth_without_m=1,
            area_with_ha=10, depth_with_m=1.5), 70000)
        self.assertAlmostEqual(ggi.ggi1_volume_captured(method="sediment",
                                                        sediment_removed_m3=4500), 4500)
        # A-12: 100 L/s during 153 days with project, 50 days before
        self.assertAlmostEqual(ggi.ggi4_habitat_flow(
            100, 100, method="conditions", days_without=50, days_with=153), 0.1 * 86400 * 103)
        # A-4 without catchment area: captured = storage potential; baseline recharge subtracted
        recharge = {"evaporation_mm": 0, "withdrawal_m3": 0, "storage_capacity_m3": 1000,
                    "times_filled": 3, "water_surface_ha": 0}
        self.assertAlmostEqual(ggi.ggi7_recharge(**recharge), 3000)
        self.assertAlmostEqual(ggi.ggi7_recharge(**recharge, baseline_recharge_m3=500), 2500)
        with self.assertRaises(ValueError):                 # catchment without coefficient
            ggi.ggi7_recharge(**recharge, catchment_area_ha=5, annual_rain_mm=800)
        # A-4 wetland: 20 ha x 5 mm/day x 60 days - 5 ha x 5 mm/day x 30 days
        self.assertAlmostEqual(ggi.ggi7_recharge(
            method="wetland", infiltration_mm_day=5, ponded_area_without_ha=5,
            ponding_days_without=30, ponded_area_with_ha=20, ponding_days_with=60), 52500)
        # A-4 groundwater: 100 ha x (12 - 10 m) x 0.15
        self.assertAlmostEqual(ggi.ggi7_recharge(
            method="groundwater", aquifer_area_ha=100, groundwater_without_m=10,
            groundwater_with_m=12, specific_yield=0.15), 300000)
        # A-3 and A-6 in GGI3 and GGI2, the same functions as WASH
        self.assertIs(wash.wash_volume_provided, ggi.ggi3_volume_provided)
        self.assertAlmostEqual(ggi.ggi3_volume_provided(method="metered", metered_volume_m3=9), 9)

    def test_wash(self):
        self.assertAlmostEqual(wash.wash_volume_provided(100, 20, 365), 730)
        self.assertAlmostEqual(wash.wash_volume_treated(1000, [1.0, 0.0]), 500)

    def test_wash_appendix_methods(self):
        """Estimation options of Appendices A-3 and A-6 (not in MATLAB)."""
        provided = wash.wash_volume_provided
        # A-3, option 4: the beneficiaries volume is capped by the supply capacity
        self.assertAlmostEqual(provided(100, 20, 365, supply_capacity_m3=500), 500)
        self.assertAlmostEqual(provided(100, 20, 365, supply_capacity_m3=1000), 730)
        self.assertAlmostEqual(provided(method="metered", metered_volume_m3=1234), 1234)
        # 2 L/s for 10 h/day during 300 days: 2/1000 * 36000 * 300 = 21600 m3
        self.assertAlmostEqual(provided(method="capacity", flow_ls=2, hours_per_day=10,
                                        duration_days=300), 21600)
        self.assertAlmostEqual(provided(method="rainwater", storage_capacity_m3=10,
                                        fills_per_year=3), 30)
        self.assertAlmostEqual(provided(method="rainwater", storage_capacity_m3=10,
                                        fills_per_year=3, available_supply_m3=25), 25)
        treated = wash.wash_volume_treated
        self.assertAlmostEqual(treated(fractions_improved=[0.5], method="capacity", flow_ls=2,
                                       hours_per_day=10, duration_days=300), 10800)
        # 1000 people * 22 L * 365 days = 8030 m3, capped by a design capacity of 5000 m3
        self.assertAlmostEqual(treated(fractions_improved=[1.0, 0.5], method="beneficiaries",
                                       beneficiaries=1000, per_capita_l_day=22,
                                       duration_days=365), 8030 * 0.75)
        self.assertAlmostEqual(treated(fractions_improved=[1.0], method="beneficiaries",
                                       beneficiaries=1000, per_capita_l_day=22,
                                       duration_days=365, design_capacity_m3=5000), 5000)
        with self.assertRaises(ValueError):
            provided(method="unknown")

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
        self.assertAlmostEqual(storage, 2)        # no soil water gained: only the recharge

    def test_soil_water_is_a_stock(self):
        """1 mm more in the soil during 4 dry days is 1 mm, not 4 (correction of 2026-12-09)."""
        spi = np.array([-1.0, -1.0, -1.0, -1.0, 1.0])
        zero = np.zeros(5)
        soil_bau, soil_nbs = np.full(5, 100.0), np.array([101.0, 101.0, 101.0, 101.0, 150.0])
        recharge, storage, _ = conservation.seasonal_benefits(
            zero, zero, soil_bau, soil_nbs, spi, 50, 1000, years=1)
        self.assertAlmostEqual(recharge, 0)
        self.assertAlmostEqual(storage, 1)        # 1 mm x 1000 m2; the wet day does not count
        # Net gains: a day with less recharge than the baseline is subtracted
        recharge, _, _ = conservation.seasonal_benefits(
            zero, np.array([2.0, -1.0, 0, 0, 5.0]), soil_bau, soil_bau, spi, 50, 1000, years=1)
        self.assertAlmostEqual(recharge, 1)
        # Without dry days nothing is stored
        _, storage, _ = conservation.seasonal_benefits(
            zero, zero, soil_bau, soil_nbs, np.ones(5), 50, 1000, years=1)
        self.assertEqual(storage, 0)


class AgriculturalCurveNumber(unittest.TestCase):
    def test_pixels_without_runoff_keep_their_cn(self):
        """Dry basin: CN 70 gives no runoff with 13.6 mm, so it keeps its CN (2026-12-09)."""
        from app.core.parameters import cn_with_agricultural_practices
        rain = np.full(100, 13.6)                     # 95th percentile of the rainy days: 13.6 mm
        cn = np.array([70.0, 70.0, 90.0, 90.0])
        mean = cn_with_agricultural_practices(rain, cn, np.ones(4))
        self.assertLess(mean, 80)                     # lower than without practices (AP1 > 0)
        self.assertGreater(mean, 70 / 2 + 85 / 2)     # the CN 90 pixels went down only a little
        # A pixel outside the portfolio is not changed
        self.assertEqual(cn_with_agricultural_practices(rain, cn, np.zeros(4)), 80)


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


class SoilWaterBalance(unittest.TestCase):
    """A-15 balance (corrected): it closes every day and the soil stays between PWP and SAT."""

    def test_balance_closes(self):
        from app.core.methods import method_a1, method_a15
        rng = np.random.default_rng(3)
        P = np.where(rng.random(1500) < 0.35, rng.gamma(0.8, 15, 1500), 0.0)
        ET, CS = rng.uniform(1, 6, 1500), 0.15 * P
        Q = method_a1(P - CS, 85.0)
        smax, fc, pwp, ks = 320.0, 135.0, 100.0, 330.0
        R, Sw, AET = method_a15(P, ET, CS, Q, smax, fc, pwp, ks)
        start = Sw[0] - (P[0] - CS[0] - Q[0] - AET[0] - R[0])
        change = np.diff(np.concatenate([[start], Sw]))
        np.testing.assert_allclose(P, CS + AET + Q + R + change, atol=1e-9)
        self.assertTrue(np.all(Sw >= pwp - 1e-9) and np.all(Sw <= smax + 1e-9))
        self.assertTrue(np.all(AET <= np.maximum(ET - CS, 0) + 1e-9))

    def test_dry_soil_and_drainage(self):
        from app.core.methods import method_a15
        zero = np.zeros(3)
        # No rain: the soil dries ever more slowly towards the wilting point, never below it
        _, Sw, AET = method_a15(zero, np.full(3, 50.0), zero, zero, 200, 120, 50, 100,
                                spin_up=False)
        self.assertTrue(np.all(np.diff(Sw) < 0) and np.all(Sw > 50.0))
        self.assertTrue(np.all(np.diff(AET) < 0))
        # Above field capacity it percolates also on days without rain
        P = np.array([150.0, 0.0, 0.0])
        R, Sw, _ = method_a15(P, zero, zero, zero, 300, 120, 50, 100, spin_up=False)
        self.assertTrue(np.all(R > 0))
        np.testing.assert_allclose(R.sum() + Sw[-1], 120 + 150)
