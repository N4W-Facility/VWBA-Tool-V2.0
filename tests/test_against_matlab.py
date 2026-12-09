"""Compares the Python methods with the results of the original MATLAB functions.

MATLAB runs with the approved corrections (tests/matlab/use_corrections.m).

The reference file is produced by tests/matlab/generate_reference.m.
Run from the repository folder:  python -m unittest discover -s tests
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np

from app.core import basin_metrics, layers, portfolio, spi, timeseries
from app.core.indicators import conservation
from app.core.methods import (
    etp_zhang, method_a1, method_a2, method_a13, method_a14, method_a15,
)
from app.core import parameters as params
from app.core.report import ReportData, read_co2_factors, write_report

DATA = Path(__file__).parent / "data"
REF = json.loads((DATA / "matlab_reference.json").read_text(encoding="utf-8"))


def arr(value, dtype=float):
    """JSON list to array; MATLAB writes NaN as null."""
    return np.array(value, dtype=dtype)


def layer(name):
    return arr(REF["layers"][name], np.float32)


def series():
    s = REF["series"]
    return (np.array(s["date"], dtype="datetime64[D]"), arr(s["P"]), arr(s["ET"]), arr(s["CS"]))


class Base(unittest.TestCase):
    def close(self, actual, expected, rtol=1e-9, atol=1e-9):
        np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol, equal_nan=True)


class Methods(Base):
    def test_a1(self):
        r = REF["a1"]
        P, CN = arr(r["P"]), arr(r["CN"])
        # MATLAB was run with column vectors of different length: implicit expansion
        grid = method_a1(P[:, None], CN[None, :])
        expected = arr(r["Q"])
        self.close(grid if expected.ndim == 2 else method_a1(P, CN), expected)

    def test_a2_a13_a14_zhang(self):
        self.close(method_a2(1250, 90, 0.35), (REF["a2"]["WV"], REF["a2"]["CV"]))
        self.close(method_a13(52340, 30, 80, 2, 5), REF["a13"])
        self.close(method_a14(9.1e6, 8.4e6, 2.3e8, 3, 0.15, 1.2e6, 4), REF["a14"])
        z = REF["zhang"]
        self.close(etp_zhang(z["P"], arr(z["f"])), arr(z["ET"]))

    def test_a15(self):
        _, P, ET, CS = series()
        for case in REF["a15"]:
            s = case["soil"]
            R, Sw, AET = method_a15(P, ET, CS, method_a1(P - CS, case["CN"]),
                                    s["Smax"], s["FC"], s["PWP"], s["Ks"])
            self.close(R, arr(case["R"]))
            self.close(Sw, arr(case["Sw"]))
            self.close(AET, arr(case["AET"]))


class DroughtIndex(Base):
    def test_distribution_fits(self):
        """RMSE of each distribution, and the same winner as MATLAB each month."""
        for case in ("spi_fits_real", "spi_fits_repeated"):
            ref = REF[case]
            monthly, expected = arr(ref["monthly"]), arr(ref["RMSE"])
            for month in range(12):
                fits = spi.fit_distributions(monthly[month::12])
                actual = np.array([fits[name][0] for name in ref["names"]])
                with self.subTest(case=case, month=month + 1):
                    self.assertEqual(int(np.argmin(actual)), int(np.argmin(expected[month])))
                    self.close(actual, expected[month], rtol=0, atol=5e-4)

    def test_monthly_totals_use_each_year(self):
        dates = np.array(["2001-01-05", "2001-01-06", "2002-01-05", "2003-12-31"],
                         dtype="datetime64[D]")
        months, totals = spi.monthly_totals(dates, [1.0, 2.0, 10.0, 7.0])
        self.assertEqual(totals.size, 36)
        self.assertEqual((totals[0], totals[12], totals[24], totals[35]), (3, 10, 0, 7))
        self.assertEqual(str(months[-1]), "2003-12-01")
        with self.assertRaises(ValueError):
            spi.monthly_totals(dates[[0, 3]], [1.0, 2.0])

    def test_spi(self):
        dates, P, _, _ = series()
        for step in (1, 3):
            ref = REF[f"spi{step}"]
            result = spi.index_spi(dates, P, step)
            np.testing.assert_array_equal(result.dates, np.array(ref["date"], dtype="datetime64[D]"))
            expected = arr(ref["SPI"])
            # Beyond |SPI| = 4 the CDF is so close to 0 or 1 that tiny differences
            # in the fitted parameters are amplified; there only sign and class count
            central = np.abs(expected) < 4
            self.close(result.spi[central], expected[central], rtol=0, atol=2e-3)
            self.close(result.spi[~central], expected[~central], rtol=0.1, atol=0)
            np.testing.assert_array_equal(result.drought_class, arr(ref["class"]))

    def test_seasonal_indicators(self):
        dates, P, ET, CS = series()
        ref = REF["swy"]
        result = conservation.cr_seasonal_analysis(
            dates, P, ET, CS, ref["CNH"], ref["CNF"], 150, 100, 50, 20, ref["BasinArea"])
        self.close(result.recharge_m3, ref["VWB_R"], rtol=1e-8)
        self.close(result.soil_water_m3, ref["VWB_Sw"], rtol=1e-8)
        with tempfile.TemporaryDirectory() as tmp:
            conservation.write_seasonal_csv(Path(tmp) / "TS_SWY.csv", result)
            lines = (Path(tmp) / "TS_SWY.csv").read_text().splitlines()
        self.assertEqual(lines[0], ref["csv_head"][0])
        for mine, theirs in zip(lines[1:40], ref["csv_head"][1:]):
            self.close([float(v) for v in mine.split(",")],
                       [float(v) for v in theirs.split(",")], rtol=1e-6, atol=2e-3)


class Layers(Base):
    def setUp(self):
        self.cs = REF["grid"]["cellsize"]
        self.area = REF["grid"]["BasinArea"]
        # Real area of the pixels of each row (MATLAB RealPixelArea, use_corrections.m)
        self.areas = arr(REF["grid"]["row_areas"]).reshape(-1, 1)
        self.table = layers.read_cn_table(DATA / "CN.csv")
        self.base = (layer("LULC"), layer("LULC_BaU"), layer("P"), layer("ETP"), layer("CN"))

    def test_basin_area(self):
        inside = np.isfinite(layer("LULC"))
        self.close((inside * self.areas).sum(), self.area)

    def test_cn_layer(self):
        self.close(layers.curve_number_layer(layer("LULC_BaU"), layer("SG"), self.table), layer("CN"))

    def test_agricultural_portfolio(self):
        # The basin mask is the one MATLAB rasterized from Basin.shp
        mask = np.where(np.isnan(arr(REF["portfolio_ap"][0]["Z"])), np.nan, 1)
        for case in REF["portfolio_ap"]:
            result = portfolio.agricultural_portfolio(*self.base, mask, case["area"], self.areas)
            np.testing.assert_array_equal(result.portfolio, arr(case["Z"]), f"area {case['area']}")

    def test_conservation_portfolio(self):
        for case in REF["portfolio_cr"]:
            result = portfolio.conservation_portfolio(*self.base, case["area"], self.areas, self.area)
            np.testing.assert_array_equal(result.portfolio, arr(case["Z"]), f"area {case['area']}")
            self.assertEqual(result.area_limited, bool(case["Check"]), f"area {case['area']}")
            if result.area_limited:     # the real area of the chosen pixels
                chosen = np.broadcast_to(self.areas, result.portfolio.shape)[result.portfolio > 0]
                self.assertEqual(result.area_ha, np.floor(min(chosen.sum(), self.area) / 1e4))

    def test_metrics_portfolio(self):
        for case in REF["portfolio_v2"]:
            result = portfolio.metrics_portfolio(*self.base, case["area"], self.cs, self.area)  # not patched
            np.testing.assert_array_equal(result.portfolio, arr(case["Z"]), f"area {case['area']}")
            self.assertEqual(result.area_limited, bool(case["Check"]))
            if result.area_limited:
                self.close(result.area_ha, case["Final"])

    def test_parameters(self):
        r = REF["params"]
        _, P, _, _ = series()
        ap, cr = arr(r["portfolio_ap"], np.float32), arr(r["portfolio_cr"], np.float32)
        depth = layer("Soil_Depth")
        w = self.areas                  # area-weighted, as the corrected MATLAB functions
        actual = {
            "CN_without": params.cn_without_practices(layer("CN"), w),
            "CN_agri": params.cn_with_agricultural_practices(P, layer("CN"), ap, w),
            "CN_cr": params.cn_with_conservation(layer("LULC_BaU"), layer("SG"), cr, self.table, w),
            "BD": params.bulk_density_mean(layer("BD"), w),
            "CO2e_b": params.co2e_without_practices(layer("SOC")),
            "CO2e_p": params.co2e_with_practices(layer("SOC"), ap),
            "CC": params.field_capacity_mean(layer("CC"), depth, self.cs, self.area, w),
            "PWP": params.wilting_point_mean(layer("PMP"), depth, self.cs, self.area, w),
            "Smax": params.max_soil_storage_mean(layer("Smax"), depth, self.cs, self.area, w),
            "Ks": params.saturated_conductivity_mean(layer("Ks"), w),
        }
        for name, value in actual.items():
            with self.subTest(name):
                # MATLAB averages these layers in single precision
                self.close(value, r[name], rtol=2e-5)

    def test_basin_series(self):
        r = REF["grid_series"]
        data = np.transpose(arr(r["data"]), (1, 2, 0))
        bbox = arr(r["bbox"]).ravel()
        P = timeseries.basin_mean_series(r["lon"], r["lat"], data, bbox)
        self.close(P, arr(r["P"]), atol=1e-6)

    def test_rivers(self):
        lines = [([1, 2, 3], [1, 2, 3]), ([8, 11, 12], [8, 11, 12]),
                 ([5, 6, 12, 13], [5, 5, 5, 5]), ([20, 21], [20, 21])]
        square = ([0, 0, 10, 10, 0, np.nan], [0, 10, 10, 0, 0, np.nan])
        kept = basin_metrics.filter_rivers_by_coverage(lines, *square)
        self.assertEqual([lines[i][0][0] for i in kept],
                         np.atleast_1d(REF["rivers"]["first_x"]).tolist())


class Report(Base):
    def test_report_matches(self):
        r = REF["report"]
        data = ReportData(
            project_name="Cuenca de prueba", description="Descripcion de prueba",
            basin_area_m2=REF["grid"]["BasinArea"], area_agricultural_ha=320.5,
            area_conservation_ha=910.25, river_length_km=412.7, lakes_area_m2=3.5e6,
            people=18234, biodiversity_areas_m2=(1.2e6, 3.4e6, 5.6e6, 7.8e6, 9.1e6, 0),
            indicator_values=r["values"], calculated=r["calculated"], included=r["included"],
            include_metrics=True, selected_metrics=(True, True, True, True),
            include_biodiversity=True, include_carbon=True, country_layer=layer("Countries"),
            co2_factors=read_co2_factors(DATA / "FactorCO2Eq.csv"), conservation_percent=40)
        with tempfile.TemporaryDirectory() as tmp:
            html = write_report(tmp, data).read_text(encoding="utf-8")
            summary = (Path(tmp) / "Report.csv").read_text(encoding="utf-8")

        def cells(text):
            body = text.split("</style>")[1]
            return [c.strip() for c in re.findall(r"<td>(.*?)</td>", body, re.S)]

        self.assertEqual(cells(html), cells(r["html"]))
        self.assertEqual(summary.strip(), r["csv"].strip())
        self.assertNotIn("<!ValueTableVWBA>", html)


if __name__ == "__main__":
    unittest.main()
