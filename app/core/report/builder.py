"""HTML and CSV report."""
import csv
import html
import re
from dataclasses import dataclass, field
from pathlib import Path

from ..paths import BASE
from ..timeseries import format_number
from .metrics import (
    DEFAULT_CONSERVATION_PERCENT, DEFAULT_ENDOWMENT_L_DAY,
    biodiversity_table, carbon_mitigation, freshwater_metrics,
)

REPORT_DIR = BASE / "config" / "report"
STATIC_IMG = BASE / "app" / "web" / "static" / "img"      # logos when there is no database (WQBA only)
WQBA_GUIDE = "Water Quality Benefit Accounting guide (World Resources Institute and partners, 2025)"
METRIC_LABELS = (
    "Estimated length of rivers benefited (km)",
    "Estimated area of wetlands benefited (ha)",
    "Estimated total volumetric water benefit (Cubic Meter per Year)",
    "Maximum potential number of people benefited downstream (people)",
)


@dataclass
class ReportData:
    """Everything the report needs.

    indicator_values, calculated and included follow indicators.INDICATORS.
    The volumetric sections need the basin (include_vwba); the water quality
    section lists the benefits given in quality (rows of wqb.describe plus
    value and unit) and their totals (wqb.totals).
    """
    project_name: str
    description: str
    basin_area_m2: float = 0.0
    include_vwba: bool = True
    quality: list = field(default_factory=list)
    quality_totals: list = field(default_factory=list)
    area_agricultural_ha: float = 0.0
    area_conservation_ha: float = 0.0
    river_length_km: float = 0.0
    lakes_area_m2: float = 0.0
    people: float = 0.0
    biodiversity_areas_m2: tuple = (0, 0, 0, 0, 0, 0)

    indicator_values: list = field(default_factory=lambda: [0.0] * 20)
    calculated: list = field(default_factory=lambda: [False] * 20)
    included: list = field(default_factory=lambda: [False] * 20)

    include_metrics: bool = False
    selected_metrics: tuple = (False, False, False, False)
    user_total_vwb_m3: float | None = None     # replaces AP2 + CR soil water
    endowment_l_day: float = DEFAULT_ENDOWMENT_L_DAY

    include_biodiversity: bool = False
    include_carbon: bool = False
    country_layer: object = None
    country_areas: object = None          # real pixel areas of country_layer (raster.cell_areas)
    co2_factors: object = None
    conservation_percent: float = DEFAULT_CONSERVATION_PERCENT

    basin_figure: str = ""
    logos_dir: str = ""      # DATABASE/Report
    organization: str = ""
    accounting_year: str = ""

    def carbon(self):
        """Mitigation rows, or None when carbon is not included."""
        if not self.include_carbon:
            return None
        return carbon_mitigation(self.country_layer, self.co2_factors, self.area_conservation_ha,
                                 self.area_agricultural_ha, self.conservation_percent, self.country_areas)


def _num(x) -> str:
    return format_number(x, "%.2f")


def _rows(rows) -> str:
    out = []
    for cells in rows:
        out.append("                <tr>\n")
        out.extend(f"                    <td>{c}</td>\n" for c in cells)
        out.append("                </tr>\n")
    return "".join(out)


def _table(headers, rows) -> str:
    head = "".join(f"                    <th>{h}</th>\n" for h in headers)
    return ("        <table>\n            <thead>\n                <tr>\n" + head
            + "                </tr>\n            </thead>\n            <tbody>\n"
            + _rows(rows) + "            </tbody>\n        </table>\n")


def indicator_info() -> list[dict]:
    """Rows of Info_html.csv, in the order of indicators.INDICATORS.

    Columns: ID, Activity, Index, Objective, Anexo, Link.
    """
    with open(REPORT_DIR / "Info_html.csv", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _indicator_table(data: ReportData) -> str:
    rows = []
    for i, item in enumerate(indicator_info()):
        if not data.included[i]:
            continue
        value = _num(data.indicator_values[i]) if data.calculated[i] else "Not calculated"
        link = f'<a href="{item["Link"]}">{item["Anexo"]}</a>'
        rows.append((item["Activity"], item["Index"], item["Objective"], value, link))
    return "            <tbody>\n" + _rows(rows) + "            </tbody>\n"


def _metrics_section(data: ReportData) -> str:
    total = None
    if data.selected_metrics[2]:      # beneficiaries need the volume to be selected
        total = data.user_total_vwb_m3
        if total is None:
            total = data.indicator_values[1] + data.indicator_values[17]
    m = freshwater_metrics(data.area_agricultural_ha, data.area_conservation_ha,
                           data.basin_area_m2, data.river_length_km, data.lakes_area_m2,
                           total, data.endowment_l_day)
    rows = [
        ("Basin area (ha)", _num(data.basin_area_m2 / 10000)),
        ("Total terrestrial intervation area (ha)", _num(m.intervention_area_ha)),
        ("Total length of rivers in the basin (km)", _num(data.river_length_km)),
        ("Total area of wetlands in the basin (ha)", _num(data.lakes_area_m2 / 10000)),
        ("Estimated total number of people in the basin (people)", "%d" % data.people),
    ]
    values = (m.rivers_km, m.wetlands_ha, m.total_vwb_m3, m.beneficiaries)
    rows += [(label, _num(v)) for label, v, chosen
             in zip(METRIC_LABELS, values, data.selected_metrics) if chosen]
    return (
        "        <h2>Metrics</h2>\n"
        "        <p>Freshwater metrics are estimated using the global databases recommended by TNC's "
        "Freshwater Metrics Guide for the 2030 Goals. For rivers, the "
        '<a href="https://www.hydrosheds.org/"> HydroSHEDS Database</a> is utilized, while for wetlands, the '
        '<a href="https://www.hydrosheds.org/products/glwd">Global Lakes and Wetlands Database</a> is employed. '
        "The metrics for rivers and wetlands are proportional to the intervention area. "
        "The total number of beneficiaries is calculated as the ratio between "
        "the Estimated total volumetric water benefit (Cubic Meter per Year) "
        f"and an endowment volume of {data.endowment_l_day:g} liters per person per day.</p>\n"
        + _table(("Metrics", "Value"), rows)
    )


def _biodiversity_section(data: ReportData) -> str:
    rows = [(name, _num(area), _num(percent)) for name, area, percent
            in biodiversity_table(data.biodiversity_areas_m2, data.basin_area_m2)]
    return (
        "\t\t<h2>Distribution of areas by importance for biodiversity</h2>\n"
        "        <p>Areas of importance for biodiversity are estimated using data generated by "
        '<a href="https://zenodo.org/records/5006332">Jung et al. (2020)</a>. '
        "The categories are defined by five regular intervals. The proportion of "
        "watershed area falling into each category is consolidated in the table.</p>\n"
        + _table(("Category", "Area (ha)", "Area (Percentage)"), rows)
    )


def _carbon_section(rows) -> str:
    return (
        "\t\t<h2>Total carbon equivalent storage</h2>\n"
        "        <p>The total carbon equivalent stored is estimated using country-specific "
        "and solution archetype-specific carbon storage factors. The value is reported in "
        "“TonC02Eq/yr”. </p>\n"
        + _table(("Intervention", "Area (ha)", "Carbon storage (TonC02Eq/yr)"),
                 [(name, _num(area), _num(total)) for name, area, total in rows])
    )


def _project_line(data: ReportData) -> str:
    """Organization and accounting year (not in the MATLAB report)."""
    parts = [f"{label}: {html.escape(value)}" for label, value in
             (("Organization", data.organization), ("Accounting year", data.accounting_year)) if value]
    return f"<p>{' &middot; '.join(parts)}</p>" if parts else ""


def _quality_value(value: float, unit: str) -> str:
    """Two decimals; bacteria counts of a million or more in scientific notation, as on screen."""
    return f"{value:.2e}" if unit == "cfu/yr" and abs(value) >= 1e6 else _num(value)


def _quality_section(data: ReportData) -> str:
    """Water quality benefits (WQBA): one row per benefit and the totals of the loads."""
    if not data.quality:
        return ""
    e = html.escape
    rows = []
    for r in data.quality:
        pollutant = r["pollutant"] + (f" ({r['constituent']})" if r.get("constituent") else "")
        rows.append((e(r["activity"]), e(pollutant), e(r["indicator"]), e(r["method"]),
                     _quality_value(r["value"], r["unit"]), e(r["unit"])))
    out = ("        <h2>Water Quality Benefit</h2>\n"
           f"        <p>Water quality benefits are estimated with the methods of Appendix D of the {WQBA_GUIDE}.</p>\n"
           + _table(("Activity", "Pollutant", "Indicator", "Method", "Benefit", "Unit"), rows))
    if data.quality_totals:
        totals = [(e(t["pollutant"] + (f" ({t['constituent']})" if t["constituent"] else "")), e(t["indicator"]),
                   str(t["count"]), _quality_value(t["value"], t["unit"]), e(t["unit"])) for t in data.quality_totals]
        out += ("        <h3>Total loads</h3>\n"
                "        <p>Loads are added only within the same pollutant and indicator. "
                "Percent reductions are not added.</p>\n"
                + _table(("Pollutant", "Indicator", "Benefits", "Total", "Unit"), totals))
    return out


def _between(text: str, start: str, end: str) -> str:
    """Remove the template block from start to end (both markers included)."""
    return re.sub(re.escape(start) + r".*?" + re.escape(end), "", text, flags=re.DOTALL)


def build_report_html(data: ReportData) -> str:
    """Fill the HTML template with the report data."""
    text = (REPORT_DIR / "Template_Report.html").read_text(encoding="utf-8")
    quality = _quality_section(data)
    title = ("Water Benefit Accounting" if data.include_vwba and quality
             else "Volumetric Water Benefit Accounting" if data.include_vwba
             else "Water Quality Benefit Accounting")
    replacements = [
        ("00-TitleReport", title),
        ("01-NameBasin", html.escape(data.project_name)),
        ("02-DescriptionBasin", html.escape(data.description)),
        ("<!ProjectInfo>", _project_line(data)),
        ("\t\t<!WQBTable>", quality),
    ]
    if data.include_vwba:
        replacements += [
            ("03-FigBasin", data.basin_figure),
            ("03-AreaAG", _num(data.area_agricultural_ha)),
            ("03-AreaCR", _num(data.area_conservation_ha)),
            ("            <!ValueTableVWBA>", _indicator_table(data)),
        ]
        if data.include_metrics:
            replacements.append(("        <!MetricTable>", _metrics_section(data)))
        if data.include_biodiversity:
            replacements.append(("\t\t<!BioTable>", _biodiversity_section(data)))
        carbon = data.carbon()
        if carbon is not None:
            replacements.append(("\t\t<!CO2Table>", _carbon_section(carbon)))
    else:
        text = _between(text, "<!VWBAStart>", "<!VWBAEnd>")
    # Logos of the database; without it (WQBA only) those of the app, and no header picture
    logos = (("Fig_Footer_1", "N4WLogo.png", "logo_n4w.png"), ("Fig_Footer_2", "TNCLogo.png", "logo_tnc.png"))
    if data.logos_dir:
        replacements.append(("Fig_Header", str(Path(data.logos_dir) / "N4W_Header.jpg")))
    else:
        text = _between(text, "<!HeaderStart>", "<!HeaderEnd>")
    for placeholder, logo, own in logos:
        replacements.append((placeholder, str(Path(data.logos_dir) / logo) if data.logos_dir else str(STATIC_IMG / own)))
    for placeholder, value in replacements:
        text = text.replace(placeholder, value)
    return text


def summary_csv(data: ReportData) -> str:
    """Content of Report.csv."""
    carbon = data.carbon()
    # MATLAB shifts the columns when carbon is not included; here they stay as zeros
    mitigation = [row[2] for row in carbon] if carbon else [0.0, 0.0, 0.0]
    categories = [(a / data.basin_area_m2) * 100 for a in data.biodiversity_areas_m2[:-1]]
    values = [_num(data.basin_area_m2 / 10000), _num(data.river_length_km),
              _num(data.lakes_area_m2 / 10000), "%d" % data.people]
    values += [_num(v) for v in mitigation + categories]
    header = ("Area (ha),Total River (km),Total Wetlands (ha),Total People,"
              "Mitigation potential - Conservation (TonC02Eq/yr),"
              "Mitigation potential - Reforestationl (TonC02Eq/yr),"
              "Mitigation potential - BMPs (TonC02Eq/yr),"
              "Very high,High,Medium,Low,Very Low")
    return header + "\n" + ",".join(values)


def write_report(project_dir, data: ReportData) -> Path:
    """Write 04-Report/Resport_VWBA.html and, with the volumetric sections, Report.csv.

    Returns the HTML path.
    """
    project = Path(project_dir)
    folder = project / "04-Report"
    folder.mkdir(parents=True, exist_ok=True)
    html_path = folder / "Resport_VWBA.html"       # file name used by the MATLAB tool
    html_path.write_text(build_report_html(data), encoding="utf-8")
    if data.include_vwba:
        (project / "Report.csv").write_text(summary_csv(data), encoding="utf-8")
    return html_path
