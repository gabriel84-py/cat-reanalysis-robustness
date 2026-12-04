"""Bring every reanalysis to one convention.

Standard dataset: variables u, v (m/s), t (K), z (geopotential height, m),
dimensions (time, level, lat, lon), level in hPa, lat ascending,
lon in [-180, 180), daily means.
"""
from pathlib import Path

import numpy as np
import xarray as xr

from ..config import COMMON_LAT, COMMON_LON, DOMAIN, LEVELS
from ..diagnostics import GRAVITY

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

_ALIASES = {
    "u": ("u", "uwnd", "u_component_of_wind", "ugrd", "UGRD", "var33"),
    "v": ("v", "vwnd", "v_component_of_wind", "vgrd", "VGRD", "var34"),
    "t": ("t", "air", "temperature", "tmp", "TMP", "ta", "var11"),
    "z": ("z", "hgt", "geopotential", "gh", "HGT", "zg", "var7"),
    "level": ("level", "pressure_level", "isobaricInhPa", "plev", "lev", "isobaric"),
    "lat": ("lat", "latitude"),
    "lon": ("lon", "longitude"),
    "time": ("time", "valid_time", "date"),
}


def _find(ds, key):
    for name in _ALIASES[key]:
        if name in ds.variables:
            return name
    return None


def standardize(ds, geopotential_is_height=None):
    """Rename, convert and sort a raw reanalysis dataset."""
    ren = {}
    for key in ("u", "v", "t", "z", "level", "lat", "lon", "time"):
        name = _find(ds, key)
        if name is None:
            raise KeyError(f"cannot find '{key}' in dataset variables {list(ds.variables)}")
        if name != key:
            ren[name] = key
    ds = ds.rename(ren)
    ds = ds[["u", "v", "t", "z"]]

    # pressure in hPa (some files store Pa)
    lev = ds["level"].values.astype(float)
    if lev.max() > 2000:
        ds = ds.assign_coords(level=lev / 100.0)
    ds = ds.sel(level=list(LEVELS))

    # geopotential (m2/s2) -> geopotential height (m)
    if geopotential_is_height is None:
        geopotential_is_height = float(ds["z"].isel(level=0).mean()) < 30000.0
    if not geopotential_is_height:
        ds["z"] = ds["z"] / GRAVITY

    # longitudes to [-180, 180), latitudes ascending
    lon = ds["lon"].values
    if lon.max() > 180:
        ds = ds.assign_coords(lon=((lon + 180) % 360) - 180)
    ds = ds.sortby("lon").sortby("lat")
    ds = ds.sel(lat=slice(DOMAIN["lat_min"], DOMAIN["lat_max"]),
                lon=slice(DOMAIN["lon_min"], DOMAIN["lon_max"]))
    return ds.transpose("time", "level", "lat", "lon").astype("float32")


def to_daily(ds):
    """Daily means (no-op for data that are already daily)."""
    times = ds["time"].values
    if len(times) > 1 and (times[1] - times[0]) < np.timedelta64(1, "D"):
        ds = ds.resample(time="1D").mean()
    return ds


def regrid_common(ds):
    """Bilinear interpolation onto the shared 1.5 degree analysis grid."""
    return ds.interp(lat=COMMON_LAT, lon=COMMON_LON, method="linear")


def raw_path(source, year):
    return RAW_DIR / source / f"{source}_{year}.nc"


def processed_path(source, year):
    return PROCESSED_DIR / source / f"diag_{source}_{year}.nc"


def save_year(ds, source, year):
    path = raw_path(source, year)
    path.parent.mkdir(parents=True, exist_ok=True)
    enc = {v: {"zlib": True, "complevel": 4} for v in ds.data_vars}
    ds.to_netcdf(path, encoding=enc)
    return path
