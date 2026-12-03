"""What each button of the app does. No UI code here.

- database_value(): the "Global Database" buttons.
- calculate():      the indicators.
- create_portfolio(), create_report().

Input keys are the "key" of each field in config/texts/*.json.
"""
from pathlib import Path
from typing import NamedTuple

import numpy as np

from . import layers, parameters, portfolio, timeseries
from .indicators import INDICATORS, agricultural, conservation, demand, infrastructure, wash
from .project import Project, ProjectError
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

def parse_inputs(fields, raw: dict, project: Project | None = None, rules=()) -> dict:
    """Convert the texts typed by the user according to each field definition.

    Params:
        fields -- Sequence of models.InputField.
        raw    -- {key: text}.
        rules  -- [left, "<=", right] of the activity (models.Activity.rules).

    Raises ActionError naming the field that is wrong.
    """
    values = {}
    for field in fields:
        text = str(raw.get(field.key, "")).strip()
        if not text:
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

def _rain(project):
    return _series(project.series_path("P"))


def _cn_without(project, database, raw):
    return parameters.cn_without_practices(project.layer("CN"))


def _cn_agricultural(project, database, raw):
    chosen = project.portfolio_layer(AGRICULTURAL_PORTFOLIO)
    return parameters.cn_with_agricultural_practices(_rain(project).values, project.layer("CN"), chosen)


def _cn_conservation(project, database, raw):
    chosen = project.portfolio_layer(CONSERVATION_PORTFOLIO)
    table = layers.read_cn_table(_require_database(database) / "CN.csv")
    return parameters.cn_with_conservation(
        project.layer("LULC_BaU"), project.layer("SG"), chosen, table)


def _existing_series(name):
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
    values = timeseries.canopy_storage_series(rain.values, project.layer("CS"))
    path = canopy_series_path(project, raw)
    timeseries.write_time_series(path, rain.dates, values, "Canopy Storage (mm)")
    return project.relative(path)


def _et_without(project, database, raw):
    rain = _rain(project)
    return demand.wcn5_et_without(rain.dates, rain.values, project.basin["forest_area_m2"],
                                  project.basin["area_m2"])


def _et_with(project, database, raw):
    try:
        affected = float(raw.get("area_ha", ""))
    except ValueError as exc:
        raise ActionError("Write the affected area first") from exc
    rain = _rain(project)
    return demand.wcn5_et_with(rain.dates, rain.values, affected,
                               project.basin["forest_area_m2"], project.basin["area_m2"])


def _soil(function, layer_name):
    def source(project, database, raw):
        values, depth = project.raster(layer_name), project.raster("Soil_Depth")
        # MATLAB takes the pixel size from Smax.tif for Smax and from Soil_Depth.tif otherwise
        cellsize = values.cellsize if layer_name == "Smax" else depth.cellsize
        return function(values.data, depth.data, cellsize, project.basin["area_m2"])
    return source


# Values that do not depend on a project
_CONSTANTS = {
    "paw_default": parameters.DEFAULT_PAW_COEFFICIENT,
    "root_depth_default": parameters.DEFAULT_ROOT_DEPTH_M,
    "per_capita_default": parameters.DEFAULT_PER_CAPITA_L_DAY,
}

_SOURCES = {
    "cn_without": _cn_without,
    "cn_agricultural": _cn_agricultural,
    "cn_conservation": _cn_conservation,
    "series_p": _existing_series("P"),
    "series_etp": _existing_series("ETP"),
    "series_cs": _canopy_series,
    "co2e_baseline": lambda p, d, r: parameters.co2e_without_practices(p.layer("SOC")),
    "co2e_practices": lambda p, d, r: parameters.co2e_with_practices(
        p.layer("SOC"), p.portfolio_layer(AGRICULTURAL_PORTFOLIO)),
    "annual_rain": lambda p, d, r: timeseries.mean_annual_total(*_rain(p)[:2]),
    "basin_area_ha": lambda p, d, r: p.basin["area_m2"] * (1 / 1e4),
    "et_without": _et_without,
    "et_with": _et_with,
    "field_capacity": _soil(parameters.field_capacity_mean, "CC"),
    "wilting_point": _soil(parameters.wilting_point_mean, "PMP"),
    "max_storage": _soil(parameters.max_soil_storage_mean, "Smax"),
    "conductivity": lambda p, d, r: parameters.saturated_conductivity_mean(p.layer("Ks")),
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
    density = parameters.bulk_density_mean(project.layer("BD"))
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
    from . import plots      # matplotlib is only needed here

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
    conservation.write_seasonal_csv(table, result)
    plots.save_seasonal_figure(figure, result)
    return Outcome({"cr_recharge": result.recharge_m3, "cr_soil_water": result.soil_water_m3},
                   [figure, table], rain.warnings + et.warnings + canopy.warnings)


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
            result = portfolio.agricultural_portfolio(*data, mask, area_ha, base.cellsize)
        else:
            result = portfolio.conservation_portfolio(
                *data, area_ha, base.cellsize, project.basin["area_m2"])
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


def create_report(project: Project | None, database, *, included, include_metrics=False,
                  selected_metrics=(False, False, False, False), user_total_vwb_m3=None,
                  endowment_l_day=150.0, include_biodiversity=False, include_carbon=False) -> Path:
    """Write the HTML report and Report.csv from the stored results.

    included follows indicators.INDICATORS.
    """
    project = _require_project(project)
    database = _require_database(database)
    basin, areas = project.basin, project.portfolio
    if include_metrics and not endowment_l_day > 0:
        raise ActionError("The volume per person must be greater than zero")
    figure = project.folder / "04-Report" / "Basin.png"
    try:
        data = ReportData(
            project_name=project.name, description=project.info.get("description", ""),
            organization=project.info.get("company", ""),
            accounting_year=str(project.info.get("year", "")),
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
            country_layer=project.layer("Countries") if include_carbon else None,
            co2_factors=read_co2_factors(database / "FactorCO2Eq.csv") if include_carbon else None,
            conservation_percent=areas["conservation_percent"],
            basin_figure=str(figure), logos_dir=str(database / "Report"))
        return write_report(project.folder, data)
    except (ProjectError, FileNotFoundError, ValueError, OSError, IndexError, KeyError) as exc:
        raise ActionError(f"The report could not be created: {exc}") from exc
