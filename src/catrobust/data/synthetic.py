"""Synthetic 'reanalyses' with a KNOWN truth, used to validate the pipeline.

One shared 'true atmosphere' (a meandering jet with daily weather, seasonal
cycle, interannual variability and a climate trend in vertical shear) is
observed by three fake reanalyses that differ only in how they see it:

  era5-like   moderate smoothing; from 1997 sharper and stronger upper jet
  jra3q-like  slightly more smoothing; same aircraft-era artifact
  20crv3-like strong smoothing, NO aircraft-era change, ends in 2015

So the correct answers are known in advance:
  * all three contain the same climate trend;
  * era5-like and jra3q-like contain an artificial step in 1997;
  * the difference (with-aircraft minus 20crv3-like) should show that step
    and nothing else.
If the experiments recover this, the method works; if not, it does not.
"""
import numpy as np
import xarray as xr

from ..config import COMMON_LAT, COMMON_LON, LEVELS
from .common import save_year

TRUTH = dict(
    shear_trend_per_year=0.004,     # +0.4 %/yr in the 200-300 hPa wind contrast
    break_year=1997,
    artifact_upper_boost=0.015,     # +1.5 % upper-level wind seen after 1997
    day_step=3,                     # one day in three (keeps the demo fast)
)

# per-dataset view of the truth: extra smoothing (deg) before/after 1997,
# whether the aircraft artifact applies, last year available, noise (m/s)
VIEWS = {
    "era5":   dict(smooth=(1.6, 1.2), aircraft=True,  last=2022, noise=1.5, seed=11),
    "jra3q":  dict(smooth=(1.9, 1.5), aircraft=True,  last=2022, noise=1.8, seed=22),
    "20crv3": dict(smooth=(3.0, 3.0), aircraft=False, last=2015, noise=2.5, seed=33),
}

STD_HEIGHT = {200: 11800.0, 250: 10400.0, 300: 9160.0}
STD_TEMP = {200: 217.0, 250: 221.0, 300: 229.0}


def _true_weather(year, n_days):
    """Daily jet parameters shared by every dataset (the 'real' atmosphere)."""
    rng = np.random.default_rng(1000 + year)
    doy = np.arange(n_days) * TRUTH["day_step"] + 1
    season = np.cos(2 * np.pi * (doy - 15) / 365.0)
    interannual = 1.0 + 0.05 * np.random.default_rng(year).standard_normal()
    return dict(
        speed=(45.0 + 12.0 * season + 6.0 * rng.standard_normal(n_days)) * interannual,
        axis=47.0 + 4.0 * rng.standard_normal(n_days) - 3.0 * season,
        amp=rng.uniform(3.0, 10.0, n_days),
        wavelength=rng.uniform(40.0, 70.0, n_days),
        phase=rng.uniform(0.0, 2 * np.pi, n_days),
        width=rng.uniform(4.0, 5.5, n_days),
        doy=doy,
    )


def make_year(source, year):
    view = VIEWS[source]
    n_days = len(range(0, 365, TRUTH["day_step"]))
    w = _true_weather(year, n_days)
    lat = COMMON_LAT[None, :, None]
    lon = COMMON_LON[None, None, :]
    rng = np.random.default_rng(view["seed"] * 100000 + year)

    after = year >= TRUTH["break_year"]
    extra = view["smooth"][1 if after else 0]
    trend = 1.0 + TRUTH["shear_trend_per_year"] * (year - 1980)

    def jet(d_idx):
        k = 2 * np.pi / w["wavelength"][d_idx]
        axis = w["axis"][d_idx] + w["amp"][d_idx] * np.sin(k * (lon + 80.0) + w["phase"][d_idx])
        slope = w["amp"][d_idx] * k * np.cos(k * (lon + 80.0) + w["phase"][d_idx])
        sig_true = w["width"][d_idx]
        sig = np.sqrt(sig_true ** 2 + extra ** 2)
        peak = w["speed"][d_idx] * sig_true / sig          # smoothing lowers the peak
        core = peak * np.exp(-((lat - axis) / sig) ** 2)
        theta = np.arctan(slope / np.cos(np.deg2rad(lat)))
        return core, theta

    u = np.empty((n_days, 3, len(COMMON_LAT), len(COMMON_LON)), np.float32)
    v = np.empty_like(u)
    profile = {200: 0.97, 250: 1.0, 300: 0.97 - 0.30 * trend}
    if view["aircraft"] and after:
        profile[200] *= 1.0 + TRUTH["artifact_upper_boost"]
    for d in range(n_days):
        core, theta = jet(d)
        for il, p in enumerate(LEVELS):
            spd = core * profile[p]
            noise_u = view["noise"] * rng.standard_normal(spd.shape[1:])
            noise_v = view["noise"] * rng.standard_normal(spd.shape[1:])
            u[d, il] = (spd * np.cos(theta))[0] + noise_u
            v[d, il] = (spd * np.sin(theta))[0] + noise_v

    t = np.empty_like(u)
    z = np.empty_like(u)
    for il, p in enumerate(LEVELS):
        t[:, il] = STD_TEMP[p] - 0.45 * (lat[0] - 45.0) + 0.0 * lon[0]
        z[:, il] = STD_HEIGHT[p] - 9.0 * (lat[0] - 45.0) + 0.0 * lon[0]

    time = np.array([np.datetime64(f"{year}-01-01") + np.timedelta64(int(dd) - 1, "D")
                     for dd in w["doy"]])
    ds = xr.Dataset(
        {name: (("time", "level", "lat", "lon"), arr) for name, arr in
         dict(u=u, v=v, t=t, z=z).items()},
        coords=dict(time=time, level=list(LEVELS), lat=COMMON_LAT, lon=COMMON_LON),
    )
    ds.attrs["note"] = "SYNTHETIC data with known truth, see catrobust.data.synthetic"
    return ds


def disable_artifact():
    """Negative control: same data generator, no aircraft-era change at all."""
    TRUTH["artifact_upper_boost"] = 0.0
    for v in VIEWS.values():
        v["smooth"] = (v["smooth"][0], v["smooth"][0])
        v["aircraft"] = False


def generate(sources=("era5", "jra3q", "20crv3"), first=1980, last=None):
    paths = []
    for s in sources:
        end = VIEWS[s]["last"] if last is None else min(last, VIEWS[s]["last"])
        for y in range(first, end + 1):
            paths.append(save_year(make_year(s, y), s, y))
    return paths
