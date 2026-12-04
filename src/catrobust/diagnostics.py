"""Clear-air turbulence (CAT) diagnostics on a latitude/longitude/pressure grid.

All functions take numpy arrays with the last two axes (lat, lon) and lat/lon
in degrees. Inputs are SI: wind in m/s, temperature in K, geopotential height
in m, pressure in hPa.

Diagnostics (computed for the 200-300 hPa layer, valid at 250 hPa):
    VWS   vertical wind shear |dV/dz|                         [1/s]
    DEF   total horizontal deformation, spherical form        [1/s]
    TI1   Ellrod-Knapp turbulence index 1 = VWS * DEF         [1/s^2]
    RI    gradient Richardson number N^2 / VWS^2              [-]
    RIINV 1 / RI (large values = more turbulence-prone)       [-]

References:
    Ellrod, G. P. and D. I. Knapp (1992), Weather and Forecasting 7, 150-165.
    Sharman, R. et al. (2006), Weather and Forecasting 21, 268-287.
"""
import numpy as np

EARTH_RADIUS = 6.371e6   # m
GRAVITY = 9.80665        # m s-2
KAPPA = 0.2857           # R_d / c_p


def potential_temperature(t, p_hpa):
    """Potential temperature (K) of air at temperature t (K) and pressure p (hPa)."""
    return t * (1000.0 / p_hpa) ** KAPPA


def vertical_wind_shear(u_up, v_up, u_lo, v_lo, z_up, z_lo):
    """Magnitude of the vertical shear vector between two levels (1/s)."""
    dz = z_up - z_lo
    return np.hypot(u_up - u_lo, v_up - v_lo) / dz


def _horizontal_derivatives(f, lat, lon):
    """d f / dx and d f / dy on the sphere (centred differences, one-sided at
    the edges). Returns arrays with the same shape as f."""
    lat_r = np.deg2rad(lat)
    lon_r = np.deg2rad(lon)
    coslat = np.cos(lat_r)[:, None]
    dfdlon = np.gradient(f, lon_r, axis=-1)
    dfdlat = np.gradient(f, lat_r, axis=-2)
    dfdx = dfdlon / (EARTH_RADIUS * coslat)
    dfdy = dfdlat / EARTH_RADIUS
    return dfdx, dfdy


def deformation(u, v, lat, lon):
    """Total deformation sqrt(DST^2 + DSH^2) with spherical metric terms.

    DST = du/dx - dv/dy - v tan(phi) / a     (stretching)
    DSH = dv/dx + du/dy + u tan(phi) / a     (shearing)

    The metric terms make solid-body rotation (u = U cos(phi), v = 0) give
    exactly zero deformation, which the test-suite checks.
    """
    tanlat = np.tan(np.deg2rad(lat))[:, None]
    dudx, dudy = _horizontal_derivatives(u, lat, lon)
    dvdx, dvdy = _horizontal_derivatives(v, lat, lon)
    dst = dudx - dvdy - v * tanlat / EARTH_RADIUS
    dsh = dvdx + dudy + u * tanlat / EARTH_RADIUS
    return np.hypot(dst, dsh)


def richardson(t_up, t_lo, p_up, p_lo, z_up, z_lo, vws):
    """Gradient Richardson number for the layer between two levels."""
    th_up = potential_temperature(t_up, p_up)
    th_lo = potential_temperature(t_lo, p_lo)
    dz = z_up - z_lo
    n2 = GRAVITY / (0.5 * (th_up + th_lo)) * (th_up - th_lo) / dz
    return n2 / np.maximum(vws ** 2, 1e-12)


def compute_all(u, v, t, z, levels, lat, lon):
    """Compute every diagnostic for arrays shaped (..., level, lat, lon).

    `levels` must contain the three pressures (upper, mid, lower), e.g.
    (200, 250, 300). Returns a dict of arrays shaped (..., lat, lon).
    """
    levels = list(levels)
    if len(levels) != 3:
        raise ValueError("expected exactly three pressure levels")
    up, mid, lo = sorted(levels)          # smallest pressure = highest level
    iu, im, il = levels.index(up), levels.index(mid), levels.index(lo)
    take = lambda a, i: np.take(a, i, axis=-3)  # noqa: E731

    vws = vertical_wind_shear(take(u, iu), take(v, iu), take(u, il), take(v, il),
                              take(z, iu), take(z, il))
    defo = deformation(take(u, im), take(v, im), lat, lon)
    ri = richardson(take(t, iu), take(t, il), float(up), float(lo),
                    take(z, iu), take(z, il), vws)
    ri_safe = np.where(ri > 1e-3, ri, 1e-3)
    return {
        "VWS": vws,
        "DEF": defo,
        "TI1": vws * defo,
        "RI": ri,
        "RIINV": 1.0 / ri_safe,
        "WSPD": np.hypot(take(u, im), take(v, im)),
    }
