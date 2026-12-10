"""What each button of the app does. No UI code here.

- database_value(): the "Global Database" buttons.
- calculate():      the indicators.
- create_portfolio(), create_report().

Input keys are the "key" of each field in config/texts/*.json.
"""
from pathlib import Path
from typing import NamedTuple

import numpy as np

from . import layers, parameters, portfolio, timeseries, wqb
from .indicators import (
    INDICATORS,
    agricultural,
    conservation,
    demand,
    infrastructure,
    wash,
)
from .project import Project, ProjectError
from .raster import cell_areas
from .report import ReportData, read_co2_factors, write_report

AGRICULTURAL_PORTFOLIO = "Portfolio_AgriPrac"
CONSERVATION_PORTFOLIO = "Portfolio_CR"

# kind -> (portfolio file, key of its area in project.portfolio)
PORTFOLIOS = {"agricultural": (AGRICULTURAL_PORTFOLIO, "area_agricultural_ha"),
              "conservation": (CONSERVATION_PORTFOLIO, "area_conservation_ha")}
# activities whose inputs depend on a portfolio
PORTFOLIO_ACTIVITIES = {"ap1": "agricultural", "ap2": "agricultural",
                        "cr_runoff": "conservation", "cr_seasonal": "conservation"}


class ActionError(Exception):
    """A message for the user."""


class Outcome(NamedTuple):
    values: dict           # {indicator key: value in m3}
    files: list            # files written
    warnings: list         # messages about the data


class PreviewProject:
    """A project whose portfolios are replaced by ones not saved yet.

    The portfolio shown on the map while the area is being chosen is built in
    memory (build_portfolio) and written only when calculating. The values of
    the database that depend on it (PORTFOLIO_SOURCES) take it from here, so
    they match the map. Everything else is the project itself.
    """

    def __init__(self, project: Project, portfolios: dict):
        self._project, self._portfolios = project, portfolios    # {file name: layer}

    def portfolio_layer(self, name: str) -> np.ndarray:
        if name in self._portfolios:
            return self._portfolios[name]
        return self._project.portfolio_layer(name)

    def __getattr__(self, attribute):
        return getattr(self._project, attribute)


def _require_project(project) -> Project:
    if project is None:
        raise ActionError("Open a project first")
    return project


def _require_database(database) -> Path:
    if database is None:
        raise ActionError("The global database was not found: choose its folder")
    return Path(database)


# --------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------

def applicable_inputs(fields, raw: dict) -> list:
    """The fields that apply to the method chosen in raw (InputField.when).

    A choice that was never saved takes its default (projects saved before the
    choice existed keep the MATLAB method).
    """
    chosen = {f.key: str(raw.get(f.key, "")).strip() or str(f.default)
              for f in fields if f.type == "choice"}
    return [f for f in fields if all(chosen.get(k) in v for k, v in f.when.items())]


def parse_inputs(fields, raw: dict, project: Project | None = None, rules=()) -> dict:
    """Convert the texts typed by the user according to each field definition.

    Params:
        fields -- Sequence of models.InputField.
        raw    -- {key: text}.
        rules  -- [left, "<=", right] of the activity (models.Activity.rules).

    Only the fields that apply to the chosen method are read (applicable_inputs).
    An empty optional field gives None.

    Raises ActionError naming the field that is wrong.
    """
    values = {}
    for field in applicable_inputs(fields, raw):
        text = str(raw.get(field.key, "")).strip()
        if field.type == "choice":
            text = text or str(field.default)
            if text not in {o["value"] for o in field.options}:
                raise ActionError(f"{field.label}: unknown option '{text}'")
            values[field.key] = text
            continue
        if not text:
            if field.optional:
                values[field.key] = None
                continue
            raise ActionError(f"Missing value: {field.label}")
        if field.type == "series":
            path = project.absolute(text) if project else Path(text)
            if not path.is_file():
                raise ActionError(f"File not found: {field.label}")
            values[field.key] = path
        elif field.type == "fractions":
            try:
                values[field.key] = [float(t) for t in text.replace(",", ";").split(";") if t.strip()]
            except ValueError as exc:
                raise ActionError(
                    f"{field.label}: write numbers with a decimal point, separated by ';'") from exc
        else:
            try:
                number = float(text)
            except ValueError as exc:
                raise ActionError(f"{field.label}: '{text}' is not a number") from exc
            if not np.isfinite(number):
                raise ActionError(f"{field.label}: '{text}' is not a valid number")
            if field.integer and number != int(number):
                raise ActionError(f"{field.label}: it must be a whole number")
            if field.min is not None and (number <= field.min if field.min_exclusive else number < field.min):
                raise ActionError(f"{field.label}: it must be "
                                  f"{'greater than' if field.min_exclusive else 'at least'} {field.min:g}")
            if field.max is not None and number > field.max:
                raise ActionError(f"{field.label}: the maximum is {field.max:g}")
            values[field.key] = number
    labels = {f.key: f.label for f in fields}
    for left, operator, right, *message in rules:
        if operator != "<=":
            raise ValueError(f"Unknown rule operator: {operator}")
        if values.get(left) is None or values.get(right) is None:
            continue                              # a field of another method, or left empty
        if values[left] > values[right]:
            raise ActionError(message[0] if message else
                              f"{labels[left]} cannot be greater than {labels[right]}")
    return values


def _series(path) -> timeseries.TimeSeries:
    try:
        return timeseries.read_time_series(path)
    except (OSError, ValueError) as exc:
        raise ActionError(f"{Path(path).name}: {exc}") from exc


# --------------------------------------------------------------------------
# "Global Database" values
# --------------------------------------------------------------------------
# Each source reads the project layers (02-Biophysic/*.tif, clipped from the
# database when the project was created) and calls the calculation module.
# Signature: source(project, database, raw) -> number or series path, where
# raw holds the fields already typed in the form.

def _rain(project):
    # Daily precipitation series [mm] (project 02-Biophysic/P.csv)
    return _series(project.series_path("P"))


def _cn_without(project, database, raw):
    # Average CN without activities [Ad] (MATLAB: CN_Without_AgriPrac.m)
    # Mean weighted by the real pixel area (docs/estado.md)
    return parameters.cn_without_practices(project.layer("CN"), project.cell_areas("CN"))


def _cn_agricultural(project, database, raw):
    # Average CN with agricultural practices [Ad] (MATLAB: CN_With_AgriPrac.m)
    # Agricultural portfolio: 1 = pixel with practices
    chosen = project.portfolio_layer(AGRICULTURAL_PORTFOLIO)
    return parameters.cn_with_agricultural_practices(
        _rain(project).values, project.layer("CN"), chosen, project.cell_areas("CN"))


def _cn_conservation(project, database, raw):
    # Average CN with conservation and restoration [Ad] (MATLAB: CN_With_CR.m)
    # Conservation portfolio: land cover class of the activity, 0 = none
    chosen = project.portfolio_layer(CONSERVATION_PORTFOLIO)
    # CN by land cover and soil group [Ad] (database CN.csv)
    table = layers.read_cn_table(_require_database(database) / "CN.csv")
    return parameters.cn_with_conservation(
        project.layer("LULC_BaU"), project.layer("SG"), chosen, table, project.cell_areas("LULC_BaU"))


def _existing_series(name):
    # Series already in the project (P.csv [mm], ETP.csv [mm]): the field
    # receives its path relative to the project
    def source(project, database, raw):
        path = project.series_path(name)
        if not path.is_file():
            raise ActionError(f"The project has no {path.name}")
        return project.relative(path)
    return source


def canopy_rain_path(project, raw) -> Path:
    """Precipitation series of the form (field "precipitation"), or the project P.csv."""
    text = str((raw or {}).get("precipitation", "")).strip()
    path = project.absolute(text) if text else None
    return path if path is not None and path.is_file() else project.series_path("P")


def canopy_series_path(project, raw) -> Path:
    """CS.csv for the project P.csv; CS_<name>.csv next to a precipitation chosen by the user."""
    rain = canopy_rain_path(project, raw)
    if rain == project.series_path("P"):
        return project.series_path("CS")
    return rain.with_name(f"CS_{rain.stem}.csv")


def _canopy_series(project, database, raw):
    # Daily canopy storage series [mm] (MATLAB: Processing_TS_CS.m):
    # P [mm] * mean interception of the basin (CS.tif [%] / 100).
    # P is the precipitation of the form, so that the three series of the
    # seasonal analysis have the same dates. Written as CS.csv (project P) or
    # CS_<name>.csv (precipitation chosen by the user); the field gets its path
    rain = _series(canopy_rain_path(project, raw))
    values = timeseries.canopy_storage_series(rain.values, project.layer("CS"),
                                              project.cell_areas("CS"))
    path = canopy_series_path(project, raw)
    timeseries.write_time_series(path, rain.dates, values, "Canopy Storage (mm)")
    return project.relative(path)


def _et_without(project, database, raw):
    # Mean annual ET with the current forest [mm] (Zhang et al., 2001):
    # P = mean annual precipitation [mm], f = forest area / basin area [-]
    rain = _rain(project)
    return demand.wcn5_et_without(rain.dates, rain.values, project.basin["forest_area_m2"],
                                  project.basin["area_m2"])


def _et_with(project, database, raw):
    # Mean annual ET after the activity [mm] (Zhang et al., 2001): the
    # affected area [ha] typed in the form is removed from the forest
    # (limited to the forest area)
    try:
        affected = float(raw.get("area_ha", ""))
    except ValueError as exc:
        raise ActionError("Write the affected area first") from exc
    rain = _rain(project)
    return demand.wcn5_et_with(rain.dates, rain.values, affected,
                               project.basin["forest_area_m2"], project.basin["area_m2"])


def _soil(function, layer_name):
    # Average soil water content over the basin [mm] (MATLAB: CC_Avg.m,
    # PWP_Avg.m, Smax_Avg.m): water layer [%] * soil depth [mm, max 500]
    def source(project, database, raw):
        values, depth = project.raster(layer_name), project.raster("Soil_Depth")
        # MATLAB takes the pixel size from Smax.tif for Smax and from Soil_Depth.tif otherwise
        cellsize = values.cellsize if layer_name == "Smax" else depth.cellsize
        # Corrected (docs/estado.md): real area of each pixel
        return function(values.data, depth.data, cellsize, project.basin["area_m2"],
                        cell_areas(values._replace(cellsize=cellsize)))
    return source


# Values that do not depend on a project (sources in parameters/__init__.py)
_CONSTANTS = {
    # Plant available water coefficient [(m/m)/(kg/kg)] (A-14)
    "paw_default": parameters.DEFAULT_PAW_COEFFICIENT,
    # Root zone depth [m] (A-14)
    "root_depth_default": parameters.DEFAULT_ROOT_DEPTH_M,
    # Per capita water volume [L/person/day] (WASH)
    "per_capita_default": parameters.DEFAULT_PER_CAPITA_L_DAY,
}

# "source" key of config/texts/*.json -> function. Units of each value:
_SOURCES = {
    "cn_without": _cn_without,                  # [Ad]
    "cn_agricultural": _cn_agricultural,        # [Ad]
    "cn_conservation": _cn_conservation,        # [Ad]
    "series_p": _existing_series("P"),          # path of P.csv [mm]
    "series_etp": _existing_series("ETP"),      # path of ETP.csv [mm]
    "series_cs": _canopy_series,                # path of CS.csv [mm]
    # CO2e in the soil without practices [ton CO2e] (MATLAB: CO2e_Without_AgriPrac.m)
    "co2e_baseline": lambda p, d, r: parameters.co2e_without_practices(p.layer("SOC")),
    # CO2e in the soil with practices, SOC +2.7 % [ton CO2e] (MATLAB: CO2e_With_AgriPrac.m)
    "co2e_practices": lambda p, d, r: parameters.co2e_with_practices(
        p.layer("SOC"), p.portfolio_layer(AGRICULTURAL_PORTFOLIO)),
    # Mean annual precipitation [mm/year]
    "annual_rain": lambda p, d, r: timeseries.mean_annual_total(*_rain(p)[:2]),
    # Basin area [ha] = [m2] / 10 000
    "basin_area_ha": lambda p, d, r: p.basin["area_m2"] * (1 / 1e4),
    "et_without": _et_without,                  # [mm/year]
    "et_with": _et_with,                        # [mm/year]
    "field_capacity": _soil(parameters.field_capacity_mean, "CC"),       # [mm]
    "wilting_point": _soil(parameters.wilting_point_mean, "PMP"),        # [mm]
    "max_storage": _soil(parameters.max_soil_storage_mean, "Smax"),      # [mm]
    # Saturated hydraulic conductivity [mm/d] (MATLAB: Ks_Avg.m)
    "conductivity": lambda p, d, r: parameters.saturated_conductivity_mean(
        p.layer("Ks"), p.cell_areas("Ks")),
}

SOURCE_NAMES = frozenset(_SOURCES) | frozenset(_CONSTANTS)


# Values of the database that depend on a portfolio (they change with its area)
PORTFOLIO_SOURCES = ("cn_agricultural", "cn_conservation", "co2e_practices")


def database_value(source: str, project: Project | None, database=None, raw: dict | None = None):
    """Value of a "Global Database" button: a number, or a series path."""
    if source in _CONSTANTS:
        return _CONSTANTS[source]
    project = _require_project(project)
    try:
        value = _SOURCES[source](project, database, raw or {})
    except (ProjectError, FileNotFoundError, ValueError) as exc:
        raise ActionError(str(exc)) from exc
    if isinstance(value, float) and not np.isfinite(value):
        raise ActionError("The project layers give no valid value")
    return value


# --------------------------------------------------------------------------
# Indicators
# --------------------------------------------------------------------------

def _ap1(project, v):
    rain = _series(v["precipitation"])
    value = agricultural.ap1_reduced_runoff(
        rain.dates, rain.values, v["cn_without"], v["cn_with"], project.basin["area_m2"])
    return Outcome({"ap1": value}, [], rain.warnings)


def _ap2(project, v):
    area = project.portfolio["area_agricultural_ha"]
    if not area > 0:
        raise ActionError("Set the area of the agricultural portfolio first")
    density = parameters.bulk_density_mean(project.layer("BD"), project.cell_areas("BD"))
    value = agricultural.ap2_volume_captured(
        v["co2e_with"], v["co2e_baseline"], v["paw_coefficient"], v["root_depth_m"],
        area, v["recharges_per_year"], density)
    return Outcome({"ap2": value}, [], [])


def _cr_runoff(project, v):
    rain = _series(v["precipitation"])
    value = conservation.cr_avoided_runoff(
        rain.dates, rain.values, v["cn_without"], v["cn_with"], project.basin["area_m2"])
    return Outcome({"cr_runoff": value}, [], rain.warnings)


def _cr_seasonal(project, v):
    from . import plots  # matplotlib is only needed here

    rain, et, canopy = (_series(v[k]) for k in ("precipitation", "evapotranspiration", "canopy"))
    if not (rain.dates.size == et.dates.size == canopy.dates.size
            and (rain.dates == et.dates).all() and (rain.dates == canopy.dates).all()):
        raise ActionError("The three series must have the same dates")
    result = conservation.cr_seasonal_analysis(
        rain.dates, rain.values, et.values, canopy.values, v["cn_without"], v["cn_with"],
        v["max_storage"], v["field_capacity"], v["wilting_point"], v["conductivity"],
        project.basin["area_m2"])
    table = project.series_path("TS_SWY")
    figure = project.folder / "SPI.png"
    balance = project.series_path("Balance")
    conservation.write_seasonal_csv(table, result)
    conservation.write_balance_csv(balance, result)
    plots.save_seasonal_figure(figure, result)
    return Outcome({"cr_recharge": result.recharge_m3, "cr_soil_water": result.soil_water_m3},
                   [figure, table, balance], rain.warnings + et.warnings + canopy.warnings)


def _single(indicator, function):
    """Indicators that only need the typed values, passed by name."""
    def run(project, v):
        return Outcome({indicator: function(**v)}, [], [])
    return run


# activity key -> (function, needs a project)
_ACTIVITIES = {
    "ap1": (_ap1, True),
    "ap2": (_ap2, True),
    "ap3": (_single("ap3", agricultural.ap3_volume_improved), False),
    "wcn1": (_single("wcn1", demand.wcn1_reduced_withdrawal), False),
    "wcn2": (_single("wcn2", demand.wcn2_use_efficiency), False),
    "wcn3": (_single("wcn3", demand.wcn3_non_revenue_water), False),
    "wcn4": (_single("wcn4", demand.wcn4_irrigation_efficiency), False),
    "wcn5": (_single("wcn5", demand.wcn5_land_cover_restoration), False),
    "ggi1": (_single("ggi1", infrastructure.ggi1_volume_captured), False),
    "ggi2": (_single("ggi2", infrastructure.ggi2_volume_treated), False),
    "ggi3": (_single("ggi3", infrastructure.ggi3_volume_provided), False),
    "ggi4": (_single("ggi4", infrastructure.ggi4_habitat_flow), False),
    "ggi5": (_single("ggi5", infrastructure.ggi5_inundation), False),
    "ggi6": (_single("ggi6", infrastructure.ggi6_volume_improved), False),
    "ggi7": (_single("ggi7", infrastructure.ggi7_recharge), False),
    "cr_runoff": (_cr_runoff, True),
    "cr_seasonal": (_cr_seasonal, True),
    "wash_provided": (_single("wash_provided", wash.wash_volume_provided), False),
    "wash_treated": (_single("wash_treated", wash.wash_volume_treated), False),
}

ACTIVITY_KEYS = frozenset(_ACTIVITIES)


def calculate(activity: str, values: dict, project: Project | None = None) -> Outcome:
    """Run an activity with the values returned by parse_inputs()."""
    function, needs_project = _ACTIVITIES[activity]
    if needs_project:
        project = _require_project(project)
    try:
        return function(project, values)
    except (ProjectError, FileNotFoundError, ValueError) as exc:
        raise ActionError(str(exc)) from exc


def store(project: Project, activity: str, raw: dict, outcome: Outcome, edited=()) -> None:
    """Keep the typed values and the results in project.json.

    edited -- keys of the values written by the user (the rest come from the database).
    """
    project.data["inputs"][activity] = dict(raw)
    project.data.setdefault("edited", {})[activity] = sorted(edited)
    if activity in PORTFOLIO_ACTIVITIES:
        _, area_key = PORTFOLIOS[PORTFOLIO_ACTIVITIES[activity]]
        project.data.setdefault("result_areas", {})[activity] = project.portfolio[area_key]
    for key, value in outcome.values.items():
        if np.isfinite(value):
            project.results[key] = float(value)
        else:
            project.results.pop(key, None)
    project.save()


# --------------------------------------------------------------------------
# Portfolios and report
# --------------------------------------------------------------------------

def build_portfolio(kind: str, project: Project | None, area_ha: float):
    """Portfolio for an area, without writing it. Returns (result, base raster)."""
    project = _require_project(project)
    if kind not in PORTFOLIOS:
        raise ActionError(f"Unknown portfolio: {kind}")
    if not (np.isfinite(area_ha) and area_ha > 0):
        raise ActionError("The area must be greater than zero")
    try:
        base = project.raster("LULC")
        data = [base.data] + [project.layer(n) for n in ("LULC_BaU", "P", "ETP", "CN")]
        if kind == "agricultural":
            mask = np.where(np.isnan(base.data), np.nan, 1)    # LULC is clipped to the basin
            result = portfolio.agricultural_portfolio(*data, mask, area_ha, cell_areas(base))
        else:
            result = portfolio.conservation_portfolio(
                *data, area_ha, cell_areas(base), project.basin["area_m2"])
    except (ProjectError, FileNotFoundError, ValueError, OSError) as exc:
        raise ActionError(str(exc)) from exc
    if not np.any(np.nan_to_num(result.portfolio) > 0):        # conservation: stage codes
        need = ("pixels that are agriculture in both the current and the BaU land cover"
                if kind == "agricultural" else "land that the conservation portfolio can change")
        raise ActionError(f"No pixel can be selected: the basin has no {need}, "
                          "or the area is smaller than one pixel")
    return result, base


def create_portfolio(kind: str, project: Project | None, area_ha: float):
    """Create 03-Porfolio/Portfolio_*.tif. kind: 'agricultural' or 'conservation'.

    Returns (portfolio result, path). The project keeps the area reached.
    """
    result, base = build_portfolio(kind, project, area_ha)
    name, key = PORTFOLIOS[kind]
    try:
        path = project.write_portfolio(name, result.portfolio, base.geotags)
    except (ValueError, OSError) as exc:
        raise ActionError(str(exc)) from exc
    project.portfolio[key] = float(result.area_ha)
    project.save()
    return result, path


def _location_figure(folder):
    """Street map of the location (report/location.py), made once per basin; the shaded relief without internet."""
    from .report.location import save_location_figure
    report, basin = folder / "04-Report", folder / "01-Basins" / "Basin.shp"
    location = report / "BasinMap.jpg"
    fresh = location.is_file() and (not basin.is_file() or location.stat().st_mtime >= basin.stat().st_mtime)
    if fresh or save_location_figure(location, folder):
        return location
    return report / "Basin.png"


def create_report(project: Project | None, database, *, included, include_metrics=False,
                  selected_metrics=(False, False, False, False), user_total_vwb_m3=None,
                  endowment_l_day=150.0, include_biodiversity=False, include_carbon=False,
                  quality_ids=None) -> Path:
    """Write the HTML report (and Report.csv) from the stored results.

    included follows indicators.INDICATORS. The volumetric sections need VWBA and
    the basin (and the database); quality_ids are the water quality benefits to
    include, in the order of the project.
    """
    project = _require_project(project)
    # The volumetric sections need the basin and at least one result (as the Report screen)
    vwba = "vwba" in project.frameworks and project.has_basin and any(k in project.results for k in INDICATORS)
    wanted = set(quality_ids or ())
    records = [r for r in project.wqb if r.get("id") in wanted and r.get("value") is not None] \
        if "wqba" in project.frameworks else []
    if not vwba and not records:
        raise ActionError("Calculate at least one indicator, or choose a water quality benefit, for the report"
                          if "wqba" not in project.frameworks else
                          "Choose at least one water quality benefit for the report")
    if vwba and include_metrics and not endowment_l_day > 0:
        raise ActionError("The volume per person must be greater than zero")
    quality = [{**wqb.describe(r), "constituent": (r.get("constituent") or "").strip(),
                "value": r["value"], "unit": r["unit"]} for r in records]
    names = wqb.catalog()
    totals = [{**t, "pollutant": names["pollutants"].get(t["pollutant"], t["pollutant"]),
               "indicator": names["indicators"].get(t["indicator"], t["indicator"])} for t in wqb.totals(records)]
    info = {"project_name": project.name, "description": project.info.get("description", ""),
            "organization": project.info.get("company", ""),
            "accounting_year": str(project.info.get("year", "")),
            "quality": quality, "quality_totals": totals}
    try:
        if not vwba:
            logos = Path(database) / "Report" if database is not None and (Path(database) / "Report").is_dir() else None
            data = ReportData(include_vwba=False, logos_dir=str(logos) if logos else "", **info)
            return write_report(project.folder, data)
        database = _require_database(database)
        basin, areas = project.basin, project.portfolio
        figure = _location_figure(project.folder)
        countries = project.raster("Countries") if include_carbon else None
        # Only indicators with a result enter the report
        included = [inc and k in project.results for inc, k in zip(included, INDICATORS)]
        data = ReportData(
            **info,
            basin_area_m2=basin["area_m2"],
            area_agricultural_ha=areas["area_agricultural_ha"],
            area_conservation_ha=areas["area_conservation_ha"],
            river_length_km=basin["river_length_km"], lakes_area_m2=basin["lakes_area_m2"],
            people=basin["people"], biodiversity_areas_m2=tuple(basin["biodiversity_areas_m2"]),
            indicator_values=[project.results.get(k, 0.0) for k in INDICATORS],
            calculated=[k in project.results for k in INDICATORS],
            included=list(included),
            include_metrics=include_metrics, selected_metrics=tuple(selected_metrics),
            user_total_vwb_m3=user_total_vwb_m3, endowment_l_day=endowment_l_day,
            include_biodiversity=include_biodiversity, include_carbon=include_carbon,
            country_layer=countries.data if countries else None,
            country_areas=cell_areas(countries) if countries else None,
            co2_factors=read_co2_factors(database / "FactorCO2Eq.csv") if include_carbon else None,
            conservation_percent=areas["conservation_percent"],
            basin_figure=str(figure), logos_dir=str(database / "Report"))
        return write_report(project.folder, data)
    except (ProjectError, FileNotFoundError, ValueError, OSError, IndexError, KeyError) as exc:
        raise ActionError(f"The report could not be created: {exc}") from exc
