"""Genera los datos reales que muestra la maqueta (datos.js, img/ y reporte.html).

Trabaja sobre una copia temporal de ../Project_Dummy y solo lee la base de datos.
Los cálculos son los de la app (app/core). Ejecutar desde 02-Python con el Python
del entorno; tarda unos minutos:

    "$PY" -B -X utf8 docs/maqueta/generar_datos.py
"""
# `app` debe importarse antes que numpy.
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

import app  # noqa: F401  (antes de numpy)
import numpy as np
from app.core import actions, portfolio
from app.core.indicators import INDICATORS
from app.core.paths import CONFIG_DIR, THEME
from app.core.project import Project
from app.core.report import indicator_info
from PIL import Image

SAMPLE = ROOT.parent / "Project_Dummy"
DATABASE = ROOT.parent / "datos" / "DATABASE"
IMG = HERE / "img"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
AG_DEFAULT, CR_DEFAULT, RECHARGES = 579, 235, "2"


# ---------------------------------------------------------------- shapefiles
def read_shp(path, bbox=None):
    """Partes (listas de [x, y]) de un shapefile de puntos, líneas o polígonos."""
    shapes = []
    with open(path, "rb") as f:
        f.seek(100)
        while head := f.read(8):
            body = f.read(struct.unpack(">ii", head)[1] * 2)
            kind = struct.unpack("<i", body[:4])[0]
            if kind == 1:
                shapes.append([[list(struct.unpack("<2d", body[4:20]))]])
                continue
            if kind not in (3, 5):
                continue
            x0, y0, x1, y1 = struct.unpack("<4d", body[4:36])
            if bbox and (x1 < bbox[0] or x0 > bbox[2] or y1 < bbox[1] or y0 > bbox[3]):
                continue
            n_parts, n_points = struct.unpack("<ii", body[36:44])
            starts = list(struct.unpack(f"<{n_parts}i", body[44:44 + 4 * n_parts])) + [n_points]
            xy = np.frombuffer(body, "<f8", 2 * n_points, 44 + 4 * n_parts).reshape(-1, 2)
            shapes.append([np.round(xy[a:b], 5).tolist() for a, b in pairwise(starts)])
    return shapes


# ---------------------------------------------------------------- relieve
def hillshade(region, center, half=0.3, scale=10):
    """PNG con el relieve alrededor de la cuenca; devuelve sus límites."""
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(DATABASE / "DEM" / f"DEM_{region}.tif") as im:
        res = im.tag_v2[33550][0]
        tie = im.tag_v2[33922]
        left, top = tie[3] - tie[0] * res, tie[4] + tie[1] * res
        col0 = int((center[0] - half - left) / res)
        row0 = int((top - (center[1] + half)) / res)
        size = round(2 * half / res)
        dem = np.array(im.crop((col0, row0, col0 + size, row0 + size)), dtype=np.float32)
    dem[dem < -1000] = np.nan
    dem = np.nan_to_num(dem, nan=float(np.nanmin(dem)))
    big = np.array(Image.fromarray(dem).resize((size * scale,) * 2, Image.BICUBIC))
    cell = res / scale * 110567
    gy, gx = np.gradient(big, cell)
    slope = np.arctan(np.hypot(gx, gy) * 2.2)
    aspect = np.arctan2(gy, -gx)
    az, alt = math.radians(360 - 315 + 90), math.radians(45)
    shade = np.clip(np.sin(alt) * np.cos(slope)
                    + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)
    t = (big - big.min()) / (np.ptp(big) or 1)
    stops = np.array([0, .35, .65, 1])
    tint = np.array([[196, 214, 190], [226, 224, 196], [205, 186, 160], [236, 232, 226]])
    rgb = np.stack([np.interp(t, stops, tint[:, i]) for i in range(3)], axis=-1)
    rgb = np.clip(rgb * (0.55 + 0.62 * shade[..., None]), 0, 255).astype(np.uint8)
    Image.fromarray(rgb).save(IMG / "relieve.png", optimize=True)
    west, north = left + col0 * res, top - row0 * res
    return [west, north - size * res, west + size * res, north]


# ---------------------------------------------------------------- utilidades
def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Path):
        return value.name
    return value


def grid(layer, digits=1):
    values = np.round(np.asarray(layer, dtype=float), digits).ravel()
    return [None if not math.isfinite(v) else v for v in values.tolist()]


def load_views():
    views = {}
    for name in ("agricultural", "demand", "infrastructure", "conservation", "wash"):
        views[name] = json.loads((CONFIG_DIR / f"{name}.json").read_text(encoding="utf-8"))
    return views


def screen_activities():
    from app.ui.views.base_view import load_view

    return {k: a for v in load_views() for k, a in load_view(v)[1].items()}


def auto_values(project, activity):
    """Valores que hoy llena el botón Database; los que no se pueden, quedan vacíos."""
    raw = {}
    for field in activity.inputs:
        if not field.source:
            continue
        try:
            raw[field.key] = str(actions.database_value(field.source, project, DATABASE, raw))
        except actions.ActionError:
            pass
    return raw


def run(project, activity, extra=None):
    raw = auto_values(project, activity)
    raw.update(extra or {})
    outcome = actions.calculate(
        activity.key, actions.parse_inputs(activity.inputs, raw, project), project)
    return raw, outcome


def seasonal_series(project):
    """Totales mensuales de TS_SWY.csv para la gráfica."""
    data = np.genfromtxt(project.absolute("02-Biophysic/TS_SWY.csv"), delimiter=",",
                         skip_header=1)
    months = {}
    for year, month, _, spi, r_bau, r_nbs, *_ in data:
        item = months.setdefault((int(year), int(month)), [spi, 0.0, 0.0])
        item[1] += np.nan_to_num(r_bau)
        item[2] += np.nan_to_num(r_nbs)
    return [[y, m, round(float(v[0]), 3), round(v[1]), round(v[2])]
            for (y, m), v in sorted(months.items())]


def report(project, out_dir):
    html = actions.create_report(
        project, DATABASE, included=[k in project.results for k in INDICATORS],
        include_metrics=True, selected_metrics=(True,) * 4,
        include_biodiversity=True, include_carbon=True)
    text = html.read_text(encoding="utf-8")
    images = [DATABASE / "Report" / n for n in ("N4W_Header.jpg", "N4WLogo.png", "TNCLogo.png")]
    for source in images:
        shutil.copy(source, IMG / source.name)
        text = text.replace(str(source), f"img/{source.name}")
    figure = SAMPLE / "04-Report" / "Basin.png"
    shutil.copy(figure, IMG / "Basin.png")
    text = re.sub(r'src="[^"]*Basin\.png"', 'src="img/Basin.png"', text)
    (out_dir / "reporte.html").write_text(text, encoding="utf-8")
    print_pdf(out_dir / "reporte.html", out_dir / "reporte.pdf")


def print_pdf(source, target):
    """PDF del reporte con Microsoft Edge sin ventana."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run",
                        f"--user-data-dir={profile}", "--no-pdf-header-footer",
                        f"--print-to-pdf={target}", source.as_uri()], check=True, timeout=120)


def main():
    IMG.mkdir(exist_ok=True)
    screens = screen_activities()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "project"
        shutil.copytree(SAMPLE, folder, ignore=shutil.ignore_patterns("project.json"))
        project = Project.open(folder)

        basins = folder / "01-Basins"
        basin = read_shp(basins / "Basin.shp")[0]
        xs, ys = [p[0] for r in basin for p in r], [p[1] for r in basin for p in r]
        bounds = [min(xs), min(ys), max(xs), max(ys)]
        center = [(bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2]
        region = project.basin["region"]
        print("relieve y ríos...", flush=True)
        relief = hillshade(region, center)
        rivers = [part for s in read_shp(DATABASE / "Rivers" / f"Rivers_{region}.shp", relief)
                  for part in s]

        base = project.raster("LULC")
        shape = base.data.shape
        layers = {"LULC": grid(base.data, 0),
                  "LULC_BaU": grid(project.raster("LULC_BaU").data, 0),
                  **{n: grid(project.layer(n)) for n in ("CN", "P", "ETP", "DEM")}}

        # --- orden en que entran los píxeles a cada portafolio (algoritmo real)
        print("portafolios...", flush=True)
        inputs = [base.data] + [project.layer(n) for n in ("LULC_BaU", "P", "ETP", "CN")]
        mask = np.where(np.isnan(base.data), np.nan, 1)
        pixel_ha = portfolio.pixel_area_deg(base.cellsize) / 1e4
        bau = project.raster("LULC_BaU").data
        n_ag = int(((base.data == 4) & (bau == 4)).sum())
        ag_order, seen = [], set()
        for n in range(1, n_ag + 1):
            result = portfolio.agricultural_portfolio(
                *inputs, mask, (n + 0.5) * pixel_ha, base.cellsize)
            new = [int(i) for i in np.flatnonzero(result.portfolio.ravel() == 1) if i not in seen]
            seen.update(new)
            ag_order.append(new)
        cr_steps = []
        for n in range(1, 400):
            result = portfolio.conservation_portfolio(
                *inputs, (n + 0.5) * pixel_ha, base.cellsize, project.basin["area_m2"])
            flat = result.portfolio.ravel()
            cells = {int(i): int(flat[i]) for i in np.flatnonzero(flat > 0)}
            if cr_steps and cells == cr_steps[-1]:
                break
            cr_steps.append(cells)
        n_cr = len(cr_steps)

        # --- resultados reales para cada posición del control de área
        ag_counts = sorted({*range(1, n_ag + 1, 5), int(AG_DEFAULT / pixel_ha), n_ag})
        ag_results = []
        for i, n in enumerate(ag_counts):
            area = AG_DEFAULT if n == int(AG_DEFAULT / pixel_ha) else round((n + 0.5) * pixel_ha, 2)
            actions.create_portfolio("agricultural", project, area)
            values, forms = {}, {}
            for key, extra in (("ap1", None), ("ap2", {"recharges_per_year": RECHARGES})):
                forms[key], outcome = run(project, screens[key], extra)
                values.update(outcome.values)
            ag_results.append({"n": n, "area": round(area), "values": values, "forms": forms})
            if i % 25 == 0:
                print(f"  agrícola {i + 1}/{len(ag_counts)}", flush=True)
        cr_results = []
        for n in range(1, n_cr + 1):
            area = CR_DEFAULT if n == n_cr else round((n + 0.5) * pixel_ha, 2)
            actions.create_portfolio("conservation", project, area)
            values, forms = {}, {}
            for key in ("cr_runoff", "cr_seasonal"):
                forms[key], outcome = run(project, screens[key])
                values.update(outcome.values)
            cr_results.append({"n": n, "area": round(min(area, n * pixel_ha + 0.5)),
                               "values": values, "forms": forms})
            print(f"  conservación {n}/{n_cr}", flush=True)

        # --- estado inicial del proyecto y reporte
        print("reporte...", flush=True)
        actions.create_portfolio("agricultural", project, AG_DEFAULT)
        actions.create_portfolio("conservation", project, CR_DEFAULT)
        for key in ("ap1", "ap2", "cr_runoff", "cr_seasonal"):
            raw, outcome = run(
                project, screens[key], {"recharges_per_year": RECHARGES} if key == "ap2" else None)
            actions.store(project, key, raw, outcome)
        series = seasonal_series(project)
        report(project, HERE)

        auto = {k: auto_values(project, a) for k, a in screens.items()}
        data = {
            "project": {**project.info, "name": project.name, **project.basin},
            "theme": THEME["colors"],
            "views": load_views(),
            "indicators": [{"key": k, **row} for k, row in zip(INDICATORS, indicator_info())],
            "auto": auto,
            "results": project.results,
            "grid": {"rows": shape[0], "cols": shape[1], "bounds": bounds, "pixelHa": pixel_ha},
            "layers": layers,
            "basin": basin,
            "outlet": read_shp(basins / "Point.shp")[0][0][0],
            "projectRivers": [p for s in read_shp(basins / "Rivers.shp") for p in s],
            "relief": {"bounds": relief, "rivers": rivers},
            "portfolios": {
                "agricultural": {"order": ag_order, "steps": ag_results,
                                 "default": ag_counts.index(int(AG_DEFAULT / pixel_ha))},
                "conservation": {"cells": cr_steps, "steps": cr_results, "default": n_cr - 1},
            },
            "series": series,
        }
    text = json.dumps(clean(data), ensure_ascii=False, separators=(",", ":"))
    (HERE / "datos.js").write_text(f"window.DATA = {text};\n", encoding="utf-8")
    print(f"listo: datos.js ({len(text) / 1e6:.1f} MB), píxeles agrícolas {n_ag}, "
          f"conservación {n_cr}, ríos {len(rivers)}")


if __name__ == "__main__":
    main()
