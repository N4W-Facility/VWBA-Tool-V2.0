"""Build the daily climate series of the database (precipitation and ETP) as yearly netCDF-4.

Sources (left as they were downloaded, outside the database):
    P   -- CPC Global Unified Gauge-Based Analysis of Daily Precipitation V1.0
           (NOAA PSL, https://www.psl.noaa.gov/data/gridded/data.cpc.globalprecip.html):
           one precip.YYYY.nc per year, 0.5 deg, mm/day.
    ETP -- Reference ET, short crop (ETos), MERRA-2-forced ASCE Penman-Monteith
           (Hobbins et al., 2023): one ETos_YYYY.zip per year with one ETos_YYYYMMDD.nc
           per day, 0.5 x 0.625 deg, mm/day.

Output: <DATABASE>/P/Daily/P_YYYY.nc and <DATABASE>/ETP/Daily/ETP_YYYY.nc, one per year,
with the same layout for both variables so the app reads them the same way:
    - variable "value" (time, lat, lon), float32, mm/day, NaN = no data (and negative ETP);
    - full precision of the source (the earlier P.mat and ETP.mat were rounded to 0.01 mm);
    - lat from north to south and lon from -180 to 180 (cell centres), as the rasters;
    - time as days since 1900-01-01;
    - chunks of one whole year x 32 x 32 cells, deflate + shuffle: the series of a basin
      reads only the chunks around it, not the whole world for every day.
The files are written with h5py following the netCDF-4 format (dimension scales), so
they open in QGIS, xarray or Panoply without the app.

Usage (Windows python of the environment, from 02-Python):
    python -X utf8 tools/build_climate.py <P source folder> <ETP source folder> <DATABASE> [YEAR ...]
"""
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: F401, I001  (PATH of the environment before numpy)
import h5py
import numpy as np

CHUNK = 32
EPOCH = np.datetime64("1900-01-01")
SOURCES = {
    "P": ("CPC Global Unified Gauge-Based Analysis of Daily Precipitation V1.0 (NOAA PSL)",
          "https://www.psl.noaa.gov/data/gridded/data.cpc.globalprecip.html",
          "Daily total precipitation"),
    "ETP": (("Reference ET, short crop (ETos), MERRA-2-forced ASCE Penman-Monteith "
             "(Hobbins et al., 2023)"),
            "Hobbins, M. et al. (2023). Scientific Data, 10, 746",
            "Daily reference evapotranspiration (short crop)"),
}


def _clean(values, missing, negative_as_nan=False) -> np.ndarray:
    data = np.asarray(values, dtype=np.float32)
    data[np.abs(data) >= np.float32(missing) * 0.99] = np.nan
    if negative_as_nan:
        data[data < 0] = np.nan
    return data


def read_p(path: Path):
    """(dates, lat, lon, data[time, lat, lon]) of a CPC year, on the common layout."""
    with h5py.File(path, "r") as f:
        lat = f["lat"][()].astype(float)
        lon = f["lon"][()].astype(float)
        hours = f["time"][()]
        missing = abs(float(np.ravel(f["precip"].attrs["missing_value"])[0]))
        data = _clean(f["precip"][()], missing)
    dates = np.datetime64("1900-01-01T00") + hours.astype("timedelta64[h]")
    lon = np.where(lon > 180, lon - 360, lon)
    order = np.argsort(lon, kind="stable")
    if lat[0] < lat[-1]:
        lat, data = lat[::-1], data[:, ::-1]
    return dates.astype("datetime64[D]"), lat, lon[order], data[:, :, order]


def read_etp(path: Path):
    """(dates, lat, lon, data[time, lat, lon]) of an ETos year (zip of daily files)."""
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if n.endswith(".nc"))
        dates, days = [], []
        for name in names:
            with h5py.File(io.BytesIO(z.read(name)), "r") as f:
                if not days:
                    lat = f["lat"][()].astype(float)
                    lon = f["lon"][()].astype(float)
                    missing = abs(float(np.ravel(f["ETos"].attrs["missing_value"])[0]))
                # ETos has small negative values (-1 to 0 mm, condensation near the poles);
                # the earlier ETP.mat left them empty, and so does this file
                days.append(_clean(f["ETos"][0], missing, negative_as_nan=True))
            stamp = Path(name).stem.split("_")[-1]
            dates.append(np.datetime64(f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"))
    data = np.stack(days)
    if lat[0] < lat[-1]:
        lat, data = lat[::-1], data[:, ::-1]
    return np.array(dates), lat, lon, data


def write(target: Path, name: str, dates, lat, lon, data) -> None:
    if np.any(np.diff(dates) != np.timedelta64(1, "D")):
        raise ValueError(f"{target.name}: the days are not consecutive")
    source, reference, description = SOURCES[name]
    tmp = target.with_suffix(".tmp")
    with h5py.File(tmp, "w") as f:
        f.attrs.update({"Conventions": "CF-1.8", "title": f"{description}, {name}",
                        "source": source, "references": reference,
                        "history": "tools/build_climate.py: yearly file, lat north to south, "
                                   "lon -180 to 180, float32, NaN = no data"})
        axes = {}
        for key, values, attrs in (
                ("time", (dates - EPOCH).astype(np.int32),
                 {"units": "days since 1900-01-01", "calendar": "standard", "standard_name": "time",
                  "axis": "T"}),
                ("lat", lat, {"units": "degrees_north", "standard_name": "latitude", "axis": "Y"}),
                ("lon", lon, {"units": "degrees_east", "standard_name": "longitude", "axis": "X"})):
            ds = f.create_dataset(key, data=values)
            ds.attrs.update(attrs)
            ds.make_scale(key)
            axes[key] = ds
        var = f.create_dataset("value", data=data, dtype=np.float32, fillvalue=np.float32(np.nan),
                               chunks=(len(dates), min(CHUNK, len(lat)), min(CHUNK, len(lon))),
                               compression="gzip", compression_opts=4, shuffle=True)
        var.attrs.update({"units": "mm/day", "long_name": description,
                          "_FillValue": np.float32(np.nan)})
        for i, key in enumerate(("time", "lat", "lon")):
            var.dims[i].attach_scale(axes[key])
    tmp.replace(target)


def main(p_source: Path, etp_source: Path, database: Path, years: list[str]) -> None:
    jobs = {"P": (sorted(p_source.glob("precip.*.nc")), read_p),
            "ETP": (sorted(etp_source.glob("ETos_*.zip")), read_etp)}
    for name, (files, reader) in jobs.items():
        folder = database / name / "Daily"
        folder.mkdir(parents=True, exist_ok=True)
        for path in files:
            year = path.stem.replace("precip.", "").replace("ETos_", "")
            if years and year not in years:
                continue
            dates, lat, lon, data = reader(path)
            if any(d.astype(object).year != int(year) for d in dates[[0, -1]]):
                raise ValueError(f"{path.name}: dates outside {year}")
            write(folder / f"{name}_{year}.nc", name, dates, lat, lon, data)
            print(f"{name} {year}: {len(dates)} days, {data.shape[1]}x{data.shape[2]} cells, "
                  f"{np.isnan(data).mean():.0%} no data", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:])
