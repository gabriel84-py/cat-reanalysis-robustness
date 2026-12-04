"""ERA5 (ECMWF / Copernicus).

Two backends:
  cds  Copernicus Climate Data Store API (free account + ~/.cdsapirc key).
       Server-side regridding to 1.5 deg and cropping to the domain, so one
       year is ~180 MB. Recommended.
  wb2  WeatherBench2 copy on Google Cloud (anonymous, 1.5 deg, 6-hourly,
       1959 to Jan 2023). No account needed, but reads more data.
"""
import tempfile
from pathlib import Path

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


def download_year_wb2(year):
    import gcsfs  # noqa: F401  (registers the gs:// protocol)

    ds = xr.open_zarr(WB2_PATH, storage_options={"token": "anon"}, chunks=None)
    ds = ds[CDS_VARS].sel(time=str(year), level=list(LEVELS))
    lon = ds["longitude"]
    ds = ds.assign_coords(longitude=((lon + 180) % 360) - 180).sortby("longitude")
    ds = ds.sel(latitude=slice(DOMAIN["lat_min"], DOMAIN["lat_max"]),
                longitude=slice(DOMAIN["lon_min"], DOMAIN["lon_max"])).load()
    ds = to_daily(standardize(ds))
    return save_year(ds, "era5", year)


def download_year(year, backend="cds"):
    if backend == "cds":
        return download_year_cds(year)
    if backend == "wb2":
        return download_year_wb2(year)
    raise ValueError(f"unknown ERA5 backend {backend!r}")
