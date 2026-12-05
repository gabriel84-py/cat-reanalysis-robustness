"""NOAA-CIRES-DOE 20th Century Reanalysis version 3 (20CRv3).

20CRv3 assimilates ONLY surface pressure observations, so it cannot be
affected by the growth of aircraft reports. This is why it is the control
dataset of the study. It ends in 2015.

Access: PSL THREDDS server via OPeNDAP (no account). Files are daily means of
the 80-member ensemble mean on a 1 deg grid. PSL stores years up to 1980 in
Dailies/prsSI and 1981-2015 in Dailies/prsMO. Large OPeNDAP requests fail
("DAP DATADDS packet is apparently too short"), so each request is one
variable, three levels, a third of a year and a latitude band, with only
two requests in parallel (the server answers 429 above that). Truncated
replies are detected by a plausibility check and retried.

Known limitation: the ensemble mean is smoother than any single member, so
absolute shear values are lower than in ERA5. The study uses percentile
thresholds and relative trends to cancel this level difference, and
experiment E0 checks that 20CRv3 still tracks ERA5 from year to year.
"""
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import xarray as xr

from ..config import DOMAIN, LEVELS
from .common import save_year, standardize

BASE = "https://psl.noaa.gov/thredds/dodsC/Datasets/20thC_ReanV3/Dailies"
VARS = {"uwnd": "u", "vwnd": "v", "air": "t", "hgt": "z"}
LAST_YEAR = 2015


def url(var, year):
    stream = "prsSI" if year <= 1980 else "prsMO"
    return f"{BASE}/{stream}/{var}.{year}.nc"


# physical range of every single daily field at 200-300 hPa, 22-78N
VALID_RANGE = {"uwnd": (-150.0, 150.0), "vwnd": (-150.0, 150.0),
               "air": (180.0, 265.0), "hgt": (7000.0, 13500.0)}
# largest jump allowed between neighbouring 1 deg grid points on any day;
# real 20CRv3 fields stay below about 2/3 of these values, while corrupted
# replies with in-range but scrambled numbers exceed them by far
MAX_JUMP = {"uwnd": 35.0, "vwnd": 35.0, "air": 10.0, "hgt": 180.0}
PAUSE_S = 3.0  # pause after each successful request (HTTP 429 otherwise)
N_SLICES = 3  # one request = one variable, 3 levels, ~4 months, latitude band


def valid(var, vals):
    """True if every daily field is finite, in range and not flat.

    Truncated OPeNDAP replies come back silently padded with zeros or
    garbage, sometimes for only part of the request, so each time step is
    checked on its own, and so is the largest jump between neighbouring
    grid points (scrambled values can stay inside the physical range).
    """
    lo, hi = VALID_RANGE[var]
    a = np.asarray(vals).reshape(vals.shape[0], -1)
    if not np.isfinite(a).all():
        return False
    if (a.min(1) < lo).any() or (a.max(1) > hi).any():
        return False
    if not (a.std(1) > 0.1).all():
        return False
    v = np.asarray(vals)
    jump = max(np.abs(np.diff(v, axis=-1)).max(), np.abs(np.diff(v, axis=-2)).max())
    return bool(jump <= MAX_JUMP[var])


def _fetch(var, year, part, retries=8):
    """One OPeNDAP request; truncated replies (garbage values) are retried."""
    for attempt in range(retries):
        try:
            ds = xr.open_dataset(url(var, year))
            lat = ds["lat"].values
            j = np.where((lat >= DOMAIN["lat_min"] - 1) & (lat <= DOMAIN["lat_max"] + 1))[0]
            levs = list(ds["level"].values)
            k = sorted(levs.index(float(p)) for p in LEVELS)
            nt = ds.sizes["time"]
            edges = np.linspace(0, nt, N_SLICES + 1).astype(int)
            da = ds[var][edges[part]:edges[part + 1], k[0]:k[-1] + 1, j[0]:j[-1] + 1, :].load()
            ds.close()
            if not np.issubdtype(da["time"].dtype, np.datetime64):
                raise ValueError("time axis not decoded (partial reply)")
            if not valid(var, da.values):
                raise ValueError("truncated or invalid OPeNDAP reply")
            time.sleep(PAUSE_S)  # stay under the server's request-rate limit
            return da
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(10 * (attempt + 1))


def download_year(year, workers=2):
    if year > LAST_YEAR:
        raise ValueError("20CRv3 ends in 2015")
    jobs = [(v, part) for v in VARS for part in range(N_SLICES)]
    with ThreadPoolExecutor(workers) as ex:
        parts = list(ex.map(lambda j: _fetch(j[0], year, j[1]), jobs))
    by_var = {}
    for (v, _), da in zip(jobs, parts):
        by_var.setdefault(v, []).append(da)
    ds = xr.Dataset({v: xr.concat(by_var[v], dim="time") for v in VARS})
    ds = standardize(ds, geopotential_is_height=True)
    return save_year(ds, "20crv3", year)


INV = {v: k for k, v in VARS.items()}


def check_file(path):
    """List (variable, slice) pairs of a saved year that fail `valid`."""
    import xarray as xr

    ds = xr.open_dataset(path)
    nt = ds.sizes["time"]
    edges = np.linspace(0, nt, N_SLICES + 1).astype(int)
    bad = []
    for std, var in INV.items():
        for part in range(N_SLICES):
            if not valid(var, ds[std].values[edges[part]:edges[part + 1]]):
                bad.append((var, part))
    ds.close()
    return bad


def repair_year(year, workers=1):
    """Re-download only the slices of a saved year that fail the check."""
    from .common import processed_path, raw_path

    path = raw_path("20crv3", year)
    bad = check_file(path)
    if not bad:
        return path, []
    ds = xr.open_dataset(path).load()
    nt = ds.sizes["time"]
    edges = np.linspace(0, nt, N_SLICES + 1).astype(int)
    for var, part in bad:
        da = _fetch(var, year, part)
        new = _standardize_one(da, var)
        ds[VARS[var]][edges[part]:edges[part + 1]] = new.values
    path.unlink()
    save_year(ds, "20crv3", year)
    stale = processed_path("20crv3", year)   # diagnostics made from bad data
    if stale.exists():
        stale.unlink()
    return path, bad


def _standardize_one(da, var):
    """Apply to one variable the same crop and orientation as `standardize`."""
    lon = da["lon"].values
    da = da.assign_coords(lon=((lon + 180) % 360) - 180).sortby("lon").sortby("lat")
    da = da.sel(level=list(LEVELS), lat=slice(DOMAIN["lat_min"], DOMAIN["lat_max"]),
                lon=slice(DOMAIN["lon_min"], DOMAIN["lon_max"]))
    return da.transpose("time", "level", "lat", "lon").astype("float32")
