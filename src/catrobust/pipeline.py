"""From standardized yearly files to annual exceedance-frequency series.

Step 1  process_source: raw daily fields -> diagnostics on the common grid,
        one small file per year (data/processed/<source>/diag_<source>_<year>.nc)
Step 2  load_diagnostic / thresholds / exceedance_series: percentile
        thresholds over the baseline period, then the yearly fraction of
        (day, grid point) pairs above (or below) the threshold inside a box.
"""
from functools import lru_cache

import numpy as np
import xarray as xr

from . import diagnostics as dg
from .config import COMMON_LAT, COMMON_LON, LEVELS
from .data.common import processed_path, raw_path, regrid_common, to_daily

DIAG_VARS = ("VWS", "DEF", "TI1", "RIINV", "WSPD")


def available_years(source, kind="processed"):
    from .data.common import PROCESSED_DIR, RAW_DIR

    root = (PROCESSED_DIR if kind == "processed" else RAW_DIR) / source
    years = []
    for p in sorted(root.glob("*.nc")):
        try:
            years.append(int(p.stem.split("_")[-1]))
        except ValueError:
            pass
    return sorted(years)


def process_year(source, year, overwrite=False):
    out = processed_path(source, year)
    if out.exists() and not overwrite:
        return out
    ds = xr.open_dataset(raw_path(source, year)).load()
    ds = to_daily(ds)
    if not (np.array_equal(ds["lat"].values, COMMON_LAT)
            and np.array_equal(ds["lon"].values, COMMON_LON)):
        ds = regrid_common(ds)
    ds = ds.sel(level=list(LEVELS))
    diag = dg.compute_all(ds["u"].values, ds["v"].values, ds["t"].values,
                          ds["z"].values, LEVELS, COMMON_LAT, COMMON_LON)
    res = xr.Dataset(
        {k: (("time", "lat", "lon"), diag[k].astype("float32")) for k in DIAG_VARS},
        coords=dict(time=ds["time"].values, lat=COMMON_LAT, lon=COMMON_LON),
    )
    res.attrs["source"] = source
    out.parent.mkdir(parents=True, exist_ok=True)
    res.to_netcdf(out, encoding={k: {"zlib": True, "complevel": 4} for k in DIAG_VARS})
    return out


def process_source(source, years=None, overwrite=False):
    years = available_years(source, "raw") if years is None else years
    return [process_year(source, y, overwrite) for y in years]


@lru_cache(maxsize=None)
def _load(source, year):
    return xr.open_dataset(processed_path(source, year)).load()


def load_diagnostic(source, diag, years):
    """Concatenated DataArray (time, lat, lon) for the given years."""
    return xr.concat([_load(source, y)[diag] for y in years], dim="time")


def box_mask(box):
    la = COMMON_LAT[:, None]
    lo = COMMON_LON[None, :]
    return box.contains(la, lo)


def _season_sel(da, season):
    if season is None:
        return da
    months = {"DJF": (12, 1, 2), "MAM": (3, 4, 5), "JJA": (6, 7, 8), "SON": (9, 10, 11)}[season]
    return da.sel(time=da["time"].dt.month.isin(months))


def threshold(source, diag, pct, box, baseline, season=None):
    years = [y for y in available_years(source) if baseline[0] <= y <= baseline[1]]
    da = _season_sel(load_diagnostic(source, diag, years), season)
    vals = da.values[:, box_mask(box)]
    return float(np.nanpercentile(vals, pct))


def exceedance_series(source, diag, pct, box, baseline, season=None, years=None):
    """Yearly fraction (%) of box point-days above the baseline percentile.

    For RI one would count values BELOW a low percentile; the study uses
    RIINV = 1/RI instead so that 'high = turbulent' for every diagnostic.
    """
    thr = threshold(source, diag, pct, box, baseline, season)
    years = available_years(source) if years is None else years
    mask = box_mask(box)
    out = []
    for y in years:
        da = _season_sel(_load(source, y)[diag], season)
        vals = da.values[:, mask]
        out.append(100.0 * np.mean(vals > thr))
    return np.array(years), np.array(out), thr


def box_mean_series(source, diag, box, years=None, season=None):
    years = available_years(source) if years is None else years
    mask = box_mask(box)
    vals = [float(np.nanmean(_season_sel(_load(source, y)[diag], season).values[:, mask]))
            for y in years]
    return np.array(years), np.array(vals)


def frequency_map(source, diag, pct, box, baseline):
    """Climatological % of days above the (box) threshold at each grid point."""
    thr = threshold(source, diag, pct, box, baseline)
    years = [y for y in available_years(source) if baseline[0] <= y <= baseline[1]]
    da = load_diagnostic(source, diag, years)
    return 100.0 * (da > thr).mean("time")


def clear_cache():
    _load.cache_clear()


def matched_subsample(source, template, name=None):
    """Copy `source` keeping only the dates present in `template`.

    Used to check how much of a difference between ERA5 (daily means, every
    day) and JRA-3Q (00 UTC every 6th day) comes from the sampling alone.
    """
    name = name or f"{source}_on_{template}_days"
    for y in sorted(set(available_years(source)) & set(available_years(template))):
        out = processed_path(name, y)
        if out.exists():
            continue
        days = _load(template, y)["time"].values.astype("datetime64[D]")
        src = _load(source, y)
        keep = np.isin(src["time"].values.astype("datetime64[D]"), days)
        sub = src.isel(time=np.where(keep)[0])
        sub.attrs["source"] = name
        out.parent.mkdir(parents=True, exist_ok=True)
        sub.to_netcdf(out, encoding={k: {"zlib": True, "complevel": 4} for k in DIAG_VARS})
    return name
