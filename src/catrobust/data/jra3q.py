"""JRA-3Q (Japan Meteorological Agency), via NSF NCAR GDEX dataset d640000.

Product used: anl_p125 (1.25 deg isobaric analysis, 6-hourly, netCDF4 files).
GDEX publishes Kerchunk references (a parquet table giving, for every time
step, the URL, byte offset and length of the compressed field). We read those
byte ranges directly over HTTPS and decode them with numpy (shuffle + zlib),
so no kerchunk / zarr / eccodes install is needed.

Cost and sampling. One time step of one variable is ~3 MB (all 45 levels,
whole globe). Reading the four 6-hourly analyses of every day would mean
~17 GB per year, so JRA-3Q is SUBSAMPLED: the 00 UTC analysis every
`STRIDE_DAYS` days (default 6, i.e. ~61 samples per year). This is enough to
estimate yearly exceedance frequencies of percentile thresholds that are
computed on JRA-3Q itself, but values are instantaneous, not daily means.
This choice is recorded in docs/PROTOCOL.md (changes log).

This module has no import from the rest of the package at top level, so the
fetch step (`fetch_year`) can run alone on a machine that can reach GDEX:
    python src/catrobust/data/jra3q.py 1980 2015 OUTDIR
The resulting .npz files are then converted with `npz_to_raw`.
"""
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

REFS = "https://data.gdex.ucar.edu/d640000/kerchunk/anl_p125-remote-https.parq"
VARS = {"u": "ugrd-pres-an-ll125", "v": "vgrd-pres-an-ll125",
        "t": "tmp-pres-an-ll125", "z": "hgt-pres-an-ll125"}
SHAPE = (45, 145, 288)                    # pressure_level, lat, lon
LEVEL_INDEX = {200: 22, 250: 24, 300: 25}  # in the 45-level JRA-3Q axis
LAT = 90.0 - 1.25 * np.arange(145)        # north to south
LON = 1.25 * np.arange(288)               # 0 .. 358.75
T0 = np.datetime64("1947-09-01T00")       # first analysis in the references
RECORD_SIZE = 100000                      # rows per refs.<n>.parq file
STRIDE_DAYS = 6
FILL = 9.0e20


def _refs(var, cache):
    if var not in cache:
        import io

        import pyarrow.parquet as pq
        import requests

        tables = []
        for n in range(2):
            r = requests.get(f"{REFS}/{var}/refs.{n}.parq", timeout=120)
            if r.status_code != 200:
                break
            tables.append(pq.read_table(io.BytesIO(r.content)).to_pandas())
        import pandas as pd

        cache[var] = pd.concat(tables, ignore_index=True)
    return cache[var]


def _decode(blob):
    raw = zlib.decompress(blob)
    a = np.frombuffer(raw, np.uint8).reshape(4, -1).T.copy().view("<f4")
    return a.reshape(SHAPE)


def _get(session, row, retries=6):
    for attempt in range(retries):
        try:
            path, offset, size = row
            h = {"Range": f"bytes={offset}-{offset + size - 1}"}
            r = session.get(path, headers=h, timeout=120)
            if r.status_code not in (200, 206):
                raise IOError(r.status_code)
            return _decode(r.content)
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(3 * (attempt + 1))


def sample_times(year, stride=STRIDE_DAYS, hour=0):
    days = np.arange(np.datetime64(f"{year}-01-01"), np.datetime64(f"{year + 1}-01-01"),
                     np.timedelta64(stride, "D"))
    return days.astype("datetime64[h]") + np.timedelta64(hour, "h")


def fetch_year(year, levels=(200, 250, 300), box=(22, 78, -92, 22),
               stride=STRIDE_DAYS, workers=16, cache=None):
    """Return dict of arrays (time, level, lat, lon) for one year."""
    import requests

    cache = {} if cache is None else cache
    times = sample_times(year, stride)
    idx = ((times - T0) / np.timedelta64(6, "h")).astype(int)
    k = [LEVEL_INDEX[p] for p in levels]
    lat_min, lat_max, lon_min, lon_max = box
    jlat = np.where((LAT >= lat_min) & (LAT <= lat_max))[0]
    lon_signed = ((LON + 180) % 360) - 180
    jlon = np.where((lon_signed >= lon_min) & (lon_signed <= lon_max))[0]
    jlon = jlon[np.argsort(lon_signed[jlon])]
    session = requests.Session()
    session.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=workers))
    out = {}
    for std, var in VARS.items():
        refs = _refs(var, cache)
        rows = [(refs["path"].iat[i], int(refs["offset"].iat[i]), int(refs["size"].iat[i]))
                for i in idx]

        def work(row):
            a = _get(session, row)[k][:, jlat][:, :, jlon]
            return np.where(np.abs(a) > FILL, np.nan, a).astype("float32")

        with ThreadPoolExecutor(workers) as ex:
            out[std] = np.stack(list(ex.map(work, rows)))
    out["time"] = times.astype("datetime64[ns]").astype("int64")
    out["level"] = np.array(levels)
    out["lat"] = LAT[jlat]
    out["lon"] = lon_signed[jlon]
    return out


def npz_to_raw(npz_path, year):
    """Convert a fetched .npz year into the package's standard raw file."""
    import xarray as xr

    from .common import save_year, standardize

    d = np.load(npz_path)
    dims = ("time", "level", "lat", "lon")
    coords = {"time": d["time"].astype("datetime64[ns]"), "level": d["level"],
              "lat": d["lat"], "lon": d["lon"]}
    ds = xr.Dataset({v: (dims, d[v]) for v in ("u", "v", "t", "z")}, coords=coords)
    ds = standardize(ds, geopotential_is_height=True)
    return save_year(ds, "jra3q", year)


def download_year(year):
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / f"jra3q_{year}.npz"
        np.savez(p, **fetch_year(year))
        return npz_to_raw(p, year)


if __name__ == "__main__":
    y0, y1, outdir = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    outdir.mkdir(parents=True, exist_ok=True)
    cache = {}
    for y in range(y0, y1 + 1):
        target = outdir / f"jra3q_{y}.npz"
        if target.exists():
            continue
        t = time.time()
        np.savez_compressed(target, **fetch_year(y, cache=cache))
        print(y, round(time.time() - t, 1), flush=True)
