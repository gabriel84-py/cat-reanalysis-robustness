"""JRA-3Q (Japan Meteorological Agency), via NSF NCAR GDEX dataset d640000.

Product used: anl_p125 (1.25 deg isobaric analysis, 6-hourly). GDEX publishes
an intake-esm catalog whose entries point to Kerchunk references, so xarray
reads only the requested levels and region over HTTPS.

The exact variable short names in the catalog are not fixed by this code:
`list_catalog()` prints them, and `VARIABLE_CANDIDATES` lists the names we try.
If the first run fails, run `python -m catrobust jra3q-catalog` and adjust
VARIABLE_CANDIDATES (this is the only dataset-specific setting).
"""
import xarray as xr

from ..config import DOMAIN, LEVELS
from .common import save_year, standardize, to_daily

CATALOG_URL = "https://data.gdex.ucar.edu/d640000/catalogs/d640000-https.json"
PRODUCT = "anl_p125"
VARIABLE_CANDIDATES = {
    "u": ("ugrd", "ugrd-pres", "u"),
    "v": ("vgrd", "vgrd-pres", "v"),
    "t": ("tmp", "tmp-pres", "t"),
    "z": ("hgt", "hgt-pres", "gh"),
}


def _open_catalog():
    import intake  # optional dependencies: intake, intake-esm

    return intake.open_esm_datastore(CATALOG_URL)


def list_catalog():
    cat = _open_catalog()
    df = cat.df
    print("columns:", list(df.columns))
    mask = df.apply(lambda r: PRODUCT in " ".join(map(str, r.values)), axis=1)
    print(df[mask].head(40).to_string())
    return df[mask]


def _entry_for(df, candidates):
    text = df.astype(str).agg(" ".join, axis=1).str.lower()
    for name in candidates:
        hit = df[text.str.contains(PRODUCT) & text.str.contains(rf"\b{name}\b", regex=True)]
        if len(hit):
            return hit.iloc[0]
    raise KeyError(f"no {PRODUCT} entry found for any of {candidates}; run list_catalog()")


def download_year(year):
    cat = _open_catalog()
    df = cat.df
    parts = []
    for std, cands in VARIABLE_CANDIDATES.items():
        row = _entry_for(df, cands)
        path_col = "path" if "path" in df.columns else df.columns[-1]
        ds = xr.open_dataset(row[path_col], engine="kerchunk", chunks={})
        var = [v for v in ds.data_vars][0]
        ds = ds[[var]].rename({var: std})
        parts.append(ds)
    ds = xr.merge(parts, compat="override")
    tname = "time" if "time" in ds.dims else [d for d in ds.dims if "time" in d][0]
    ds = ds.sel({tname: str(year)})
    ds = standardize(ds)
    ds = ds.sel(level=list(LEVELS)).load()
    ds = to_daily(ds)
    return save_year(ds, "jra3q", year)
