"""NOAA-CIRES-DOE 20th Century Reanalysis version 3 (20CRv3).

20CRv3 assimilates ONLY surface pressure observations, so it cannot be
affected by the growth of aircraft reports. This is why it is the control
dataset of the study. It ends in 2015.

Access: PSL THREDDS server via OPeNDAP (no account). Only the three levels and
the domain are transferred. Files are daily means of the 80-member ensemble
mean, 1 deg grid (Dailies/prsMO/<var>.<year>.nc).

Known limitation: the ensemble mean is smoother than any single member, so
absolute shear values are lower than in ERA5. The study uses percentile
thresholds and relative trends to cancel this level difference, and
experiment E0 checks that 20CRv3 still tracks ERA5 from year to year.
"""
import xarray as xr

from ..config import DOMAIN, LEVELS
from .common import save_year, standardize

OPENDAP = "https://psl.noaa.gov/thredds/dodsC/Datasets/20thC_ReanV3/Dailies/prsMO/{var}.{year}.nc"
VARS = {"uwnd": "u", "vwnd": "v", "air": "t", "hgt": "z"}


def _subset(ds):
    # file longitudes are 0..359; the domain crosses Greenwich
    west = ds.sel(lon=slice(360 + DOMAIN["lon_min"], 359.99))
    east = ds.sel(lon=slice(0, DOMAIN["lon_max"]))
    ds = xr.concat([west, east], dim="lon")
    lat = ds["lat"]
    lat_slice = (slice(DOMAIN["lat_max"], DOMAIN["lat_min"]) if lat[0] > lat[-1]
                 else slice(DOMAIN["lat_min"], DOMAIN["lat_max"]))
    return ds.sel(lat=lat_slice, level=list(LEVELS))


def download_year(year):
    parts = []
    for name in VARS:
        ds = xr.open_dataset(OPENDAP.format(var=name, year=year))
        parts.append(_subset(ds[[name]]).load())
    ds = xr.merge(parts)
    ds = standardize(ds, geopotential_is_height=True)
    return save_year(ds, "20crv3", year)
