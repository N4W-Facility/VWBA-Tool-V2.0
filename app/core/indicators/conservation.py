"""Land conservation and restoration: avoided runoff, recharge and seasonal storage.

MATLAB: Button_CR, Button_Processing_4 (App_1) and Plot_TS_SWY.m.
"""
from pathlib import Path
from typing import NamedTuple

import numpy as np

from ..methods import method_a1, method_a15
from ..spi import SPIResult, index_spi
from ..timeseries import date_parts, format_number, mean_annual_total


class SeasonalResult(NamedTuple):
    recharge_m3: float             # CR recharge indicator
    soil_water_m3: float           # CR seasonal water storage indicator
    dates: np.ndarray
    precipitation: np.ndarray      # mm
    spi: SPIResult                 # monthly
    spi_daily: np.ndarray          # SPI of the month of each date
    recharge_bau: np.ndarray       # mm
    recharge_nbs: np.ndarray       # mm
    soil_water_bau: np.ndarray     # mm
    soil_water_nbs: np.ndarray     # mm
    recharge_gain_m3: np.ndarray   # daily benefit, never negative
    basin_area_m2: float
    # Other variables of the daily balance (mm), for the comparison of both scenarios
    canopy_storage: np.ndarray | None = None
    evapotranspiration: np.ndarray | None = None   # potential (reference) ET
    runoff_bau: np.ndarray | None = None
    runoff_nbs: np.ndarray | None = None
    actual_et_bau: np.ndarray | None = None        # from the soil, without the canopy storage
    actual_et_nbs: np.ndarray | None = None


def cr_avoided_runoff(dates, precipitation, cn_without, cn_with, basin_area_m2) -> float:
    """CR (A-1): mean annual runoff avoided (m3/yr)."""
    difference = (mean_annual_total(dates, method_a1(precipitation, cn_without))
                  - mean_annual_total(dates, method_a1(precipitation, cn_with)))
    return (difference / 1000) * basin_area_m2


def spi_on_dates(dates, spi: SPIResult) -> np.ndarray:
    """Monthly SPI repeated on each date of its month.

    As in MATLAB, any NaN month makes the whole result NaN.
    """
    year, month, _ = date_parts(dates)
    if np.isnan(spi.spi).any():
        return np.full(year.size, np.nan)
    spi_year, spi_month, _ = date_parts(spi.dates)
    lookup = {(y, m): v for y, m, v in zip(spi_year, spi_month, spi.spi)}
    return np.array([lookup.get((y, m), 0.0) for y, m in zip(year, month)])


def seasonal_benefits(recharge_bau, recharge_nbs, soil_water_bau, soil_water_nbs,
                      spi_daily, wilting_point, basin_area_m2, years):
    """Benefits on the dry days (SPI < 0), as volumes per year.

    Only the dry periods count: a methodological decision of the tool (the
    season of interest of Appendix A-15 is the months with SPI < 0).

    Recharge is a flow: the net daily gains are added and divided by the
    years of the series (MATLAB always divides by 10).

    Seasonal storage = mean available soil water gained on the dry days
    (soil water above the wilting point is a stock: adding it day by day
    would count the same water every day) + recharge gained on the dry days.

    Corrected (approved on 2026-12-09, docs/estado.md): MATLAB added the daily
    soil water of every dry day, and set to zero the days in which the project
    gives less than the baseline before adding.

    years -- Number of years of the series.

    Returns (recharge_m3, soil_water_m3, daily_recharge_gain_m3).
    """
    to_m3 = (1 / 1000) * basin_area_m2
    gain = (recharge_nbs - recharge_bau) * to_m3
    dry = spi_daily < 0
    recharge = float(np.nansum(gain[dry])) / years

    available_nbs = np.fmax(soil_water_nbs - wilting_point, 0)
    available_bau = np.fmax(soil_water_bau - wilting_point, 0)
    stored = (available_nbs - available_bau)[dry] * to_m3
    # Without dry days there is no season of interest: no stored water
    mean_stored = float(np.nanmean(stored)) if np.isfinite(stored).any() else 0.0
    return recharge, mean_stored + recharge, gain


def cr_seasonal_analysis(dates, precipitation, evapotranspiration, canopy_storage,
                         cn_without, cn_with, max_storage, field_capacity,
                         wilting_point, conductivity, basin_area_m2) -> SeasonalResult:
    """Full flow of the recharge and seasonal storage indicators.

    Runoff (A-1) -> soil water balance (A-15) for both scenarios -> SPI ->
    benefits on dry days. Series are daily and in mm; soil parameters in mm
    (conductivity in mm/d).
    """
    P = np.asarray(precipitation, dtype=float)
    # Corrected (docs/estado.md): the runoff of the balance comes from the net
    # precipitation P - CS (Appendix A-15, equation 4), so CS + Q never exceeds P
    net = P - np.asarray(canopy_storage, dtype=float)
    runoff_bau = method_a1(net, cn_without)
    runoff_nbs = method_a1(net, cn_with)
    soil = (max_storage, field_capacity, wilting_point, conductivity)
    r_bau, sw_bau, et_bau = method_a15(P, evapotranspiration, canopy_storage, runoff_bau, *soil)
    r_nbs, sw_nbs, et_nbs = method_a15(P, evapotranspiration, canopy_storage, runoff_nbs, *soil)

    spi = index_spi(dates, P)
    daily = spi_on_dates(dates, spi)
    years = np.unique(date_parts(dates)[0]).size
    recharge, storage, gain = seasonal_benefits(r_bau, r_nbs, sw_bau, sw_nbs, daily,
                                                wilting_point, basin_area_m2, years)
    return SeasonalResult(recharge, storage, np.asarray(dates), P, spi, daily,
                          r_bau, r_nbs, sw_bau, sw_nbs, gain, basin_area_m2,
                          np.asarray(canopy_storage, dtype=float),
                          np.asarray(evapotranspiration, dtype=float),
                          runoff_bau, runoff_nbs, et_bau, et_nbs)


def write_seasonal_csv(path, result: SeasonalResult) -> None:
    """Write TS_SWY.csv (daily SPI, recharge and soil water in m3)."""
    to_m3 = result.basin_area_m2 / 1000
    year, month, day = date_parts(result.dates)
    columns = (result.spi_daily, result.recharge_bau * to_m3, result.recharge_nbs * to_m3,
               result.soil_water_bau * to_m3, result.soil_water_nbs * to_m3)
    # The repeated "BaU" in the last header is in the original file
    lines = ["Year,Month,day,SPI,Recharge - BaU (m3),Recharge - NbS (m3),Sw - BaU (m3),Sw - BaU (m3)"]
    for i in range(year.size):
        values = ",".join(format_number(c[i]) for c in columns)
        lines.append(f"{year[i]},{month[i]},{day[i]},{values}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# Water balance of both scenarios (Balance.csv and the panel of the CR tab)
# --------------------------------------------------------------------------
BALANCE_HEADER = ("Year,Month,Day,SPI,P (mm),CS (mm),PET (mm),"
                  "Q without (mm),ETa without (mm),R without (mm),SW without (mm),"
                  "Q with (mm),ETa with (mm),R with (mm),SW with (mm)")


def write_balance_csv(path, result: SeasonalResult) -> None:
    """Write Balance.csv: every daily variable of the soil water balance of both scenarios (mm).

    ETa is the actual evapotranspiration from the soil; the canopy storage CS evaporates
    on top of it. Each day P = CS + Q + ETa + R + change of SW.
    """
    year, month, day = date_parts(result.dates)
    clean = (lambda v: np.nan_to_num(np.asarray(v, dtype=float)))
    columns = (result.spi_daily, clean(result.precipitation), clean(result.canopy_storage),
               clean(result.evapotranspiration),
               result.runoff_bau, result.actual_et_bau, result.recharge_bau, result.soil_water_bau,
               result.runoff_nbs, result.actual_et_nbs, result.recharge_nbs, result.soil_water_nbs)
    lines = [BALANCE_HEADER]
    for i in range(year.size):
        values = ",".join(format_number(c[i], "%.6f") for c in columns)
        lines.append(f"{year[i]},{month[i]},{day[i]},{values}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def balance_summary(path, area_m2, field_capacity=None, wilting_point=None) -> dict:
    """Annual means and monthly series of Balance.csv, for the whole year and the dry days.

    Returns {"years", "area_m2", "periods": {"all"|"dry": {"flows": [...], "stocks": [...]}},
    "monthly": [[year, month, SPI, P, CS, PET, Q0, Q1, ETa0, ETa1, R0, R1, SW0, SW1], ...]}.
    Flows are mm/yr (sums divided by the years of the series); 0 = without, 1 = with project.
    """
    data = np.atleast_2d(np.genfromtxt(path, delimiter=",", skip_header=1))
    year, month, spi = data[:, 0].astype(int), data[:, 1].astype(int), data[:, 3]
    P, CS, PET = data[:, 4], data[:, 5], data[:, 6]
    scen = [data[:, 7:11], data[:, 11:15]]          # Q, ETa, R, SW of each scenario
    years = max(np.unique(year).size, 1)
    changes = []
    for s in scen:
        q, eta, r, sw = s.T
        start = sw[0] - (P[0] - CS[0] - q[0] - eta[0] - r[0])
        changes.append(np.diff(np.concatenate([[start], sw])))
    available = None if field_capacity is None or wilting_point is None else \
        float(field_capacity) - float(wilting_point)

    def period(mask):
        per_year = (lambda v: float(np.sum(v[mask]) / years))
        flows = [["Precipitation (P)", per_year(P), per_year(P)],
                 ["Canopy storage evaporated (CS)", per_year(CS), per_year(CS)],
                 ["Runoff (Q)", *(per_year(s[:, 0]) for s in scen)],
                 ["Actual evapotranspiration from the soil (ETa)", *(per_year(s[:, 1]) for s in scen)],
                 ["Recharge (R)", *(per_year(s[:, 2]) for s in scen)],
                 ["Change of soil water (ΔSW)", *(per_year(c) for c in changes)]]
        closure = [flows[0][k] - sum(row[k] for row in flows[1:]) for k in (1, 2)]
        flows.append(["Balance closure (P − all the rest)", *closure])
        stocks = []
        if mask.any():
            stocks.append(["Mean soil water (mm)", *(float(np.mean(s[mask, 3])) for s in scen)])
            if available is not None:
                stocks.append(["Mean water available to plants, above the wilting point (mm)",
                               *(float(np.mean(np.maximum(s[mask, 3] - float(wilting_point), 0)))
                                 for s in scen)])
                stocks.append(["Days a year above field capacity (draining)",
                               *(float(np.sum(s[mask, 3] > float(field_capacity) + 1e-6) / years)
                                 for s in scen)])
                stress = float(wilting_point) + 0.5 * available
                stocks.append(["Days a year with water stress (less than half the available water)",
                               *(float(np.sum(s[mask, 3] < stress) / years) for s in scen)])
        return {"flows": flows, "stocks": stocks, "days": int(mask.sum())}

    monthly = []
    for y, m in sorted(set(zip(year.tolist(), month.tolist()))):
        k = (year == y) & (month == m)
        sums = [float(np.sum(v[k])) for v in (P, CS, PET)]
        pairs = []
        for col in range(4):
            agg = np.mean if col == 3 else np.sum
            pairs += [float(agg(scen[0][k, col])), float(agg(scen[1][k, col]))]
        monthly.append([y, m, float(spi[k][0]), *sums, *pairs])
    return {"years": years, "area_m2": float(area_m2),
            "periods": {"all": period(np.ones(year.size, bool)), "dry": period(spi < 0)},
            "monthly": [[(round(v, 3) if np.isfinite(v) else None) if isinstance(v, float) else v
                         for v in row] for row in monthly]}
