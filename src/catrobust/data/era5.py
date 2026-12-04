"""ERA5 (ECMWF / Copernicus).

Two backends:
  cds  Copernicus Climate Data Store API (free account + ~/.cdsapirc key).
       Server-side regridding to 1.5 deg and cropping to the domain, so one
       year is ~180 MB. Needed after 2022.
  wb2  WeatherBench2 copy on Google Cloud (anonymous, 1.5 deg, 6-hourly,
       1959 to Jan 2023). No account needed. Default: raw zarr chunks are read
       in parallel over HTTPS (~7.5 GB transferred, ~1 min per year).
"""
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import xarray as xr

from ..config import DOMAIN, LEVELS
from .common import save_year, standardize, to_daily

WB2_PATH = ("gs://weatherbench2/datasets/era5/"
            "1959-2023_01_10-6h-240x121_equiangular_with_poles_conservative.zarr")
CDS_VARS = ["u_component_of_wind", "v_component_of_wind", "temperature", "geopotential"]


def _area():
    # CDS order: North, West, South, East
    return [DOMAIN["lat_max"], DOMAIN["lon_min"], DOMAIN["lat_min"], DOMAIN["lon_max"]]


def download_year_cds(year):
    import cdsapi  # imported lazily: optional dependency

    client = cdsapi.Client()
    request = {
        "product_type": ["reanalysis"],
        "variable": CDS_VARS,
        "pressure_level": [str(p) for p in LEVELS],
        "year": [str(year)],
        "month": [f"{m:02d}" for m in range(1, 13)],
        "day": [f"{d:02d}" for d in range(1, 32)],
        "time": ["00:00", "06:00", "12:00", "18:00"],
        "grid": [1.5, 1.5],
        "area": _area(),
        "data_format": "netcdf",
        "download_format": "unarchived",
    }
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / f"era5_{year}.nc"
        client.retrieve("reanalysis-era5-pressure-levels", request, str(target))
        ds = xr.open_dataset(target).load()
    ds = to_daily(standardize(ds))
    return save_year(ds, "era5", year)


WB2_HTTP = ("https://storage.googleapis.com/weatherbench2/datasets/era5/"
            "1959-2023_01_10-6h-240x121_equiangular_with_poles_conservative.zarr")
WB2_LEVELS = (50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000)
WB2_CHUNK_T = 8          # 8 x 6 h = 2 days per chunk
WB2_SHAPE = (13, 240, 121)  # level, longitude, latitude
WB2_T0 = np.datetime64("1959-01-01T00")


def _wb2_chunk(session, var, k, retries=5):
    """Download and decode one zarr chunk (8 time steps, all levels, globe)."""
    import numcodecs

    url = f"{WB2_HTTP}/{var}/{k}.0.0.0"
    for attempt in range(retries):
        try:
            r = session.get(url, timeout=120)
            r.raise_for_status()
            raw = numcodecs.Blosc().decode(r.content)
            arr = np.frombuffer(raw, dtype="<f4")
            return arr.reshape((-1,) + WB2_SHAPE)
        except Exception:  # network hiccup: retry with backoff
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)


def download_year_wb2(year, workers=16):
    """Fetch one year straight from the public WeatherBench2 zarr store.

    Reads raw chunks over HTTPS (no gcsfs needed), keeps levels 200/250/300
    and the analysis domain, and averages the four 6-hourly analyses per day.
    The WB2 grid (1.5 deg, lon 0..358.5, lat -90..90) contains the common
    analysis grid exactly, so no interpolation is done.
    """
    import requests

    t0 = int((np.datetime64(f"{year}-01-01T00") - WB2_T0) / np.timedelta64(6, "h"))
    t1 = int((np.datetime64(f"{year + 1}-01-01T00") - WB2_T0) / np.timedelta64(6, "h"))
    k0, k1 = t0 // WB2_CHUNK_T, (t1 - 1) // WB2_CHUNK_T
    lev_idx = [WB2_LEVELS.index(p) for p in LEVELS]
    lon_all = np.arange(240) * 1.5
    lat_all = -90 + np.arange(121) * 1.5
    lon_signed = ((lon_all + 180) % 360) - 180
    jlon = np.where((lon_signed >= DOMAIN["lon_min"]) & (lon_signed <= DOMAIN["lon_max"]))[0]
    jlon = jlon[np.argsort(lon_signed[jlon])]
    jlat = np.where((lat_all >= DOMAIN["lat_min"]) & (lat_all <= DOMAIN["lat_max"]))[0]

    session = requests.Session()
    adapter = requests.adapters.HTTPAdapter(pool_connections=workers, pool_maxsize=workers)
    session.mount("https://", adapter)
    out = {}
    jobs = [(v, k) for v in CDS_VARS for k in range(k0, k1 + 1)]

    def work(job):
        var, k = job
        a = _wb2_chunk(session, var, k)
        a = a[:, lev_idx][:, :, jlon][:, :, :, jlat]          # t, lev, lon, lat
        return job, np.ascontiguousarray(a.transpose(0, 1, 3, 2))  # t, lev, lat, lon

    with ThreadPoolExecutor(workers) as ex:
        for (var, k), a in ex.map(work, jobs):
            out[(var, k)] = a
    data = {}
    for var in CDS_VARS:
        full = np.concatenate([out[(var, k)] for k in range(k0, k1 + 1)], axis=0)
        data[var] = full[t0 - k0 * WB2_CHUNK_T: t1 - k0 * WB2_CHUNK_T]
    times = WB2_T0 + np.arange(t0, t1) * np.timedelta64(6, "h")
    coords = {"time": times, "level": list(LEVELS),
              "latitude": lat_all[jlat], "longitude": lon_signed[jlon]}
    dims = ("time", "level", "latitude", "longitude")
    ds = xr.Dataset({v: (dims, data[v]) for v in CDS_VARS}, coords=coords)
    ds = to_daily(standardize(ds, geopotential_is_height=False))
    return save_year(ds, "era5", year)


def download_year(year, backend="wb2"):
    if backend == "cds":
        return download_year_cds(year)
    if backend == "wb2":
        return download_year_wb2(year)
    raise ValueError(f"unknown ERA5 backend {backend!r}")
