import numpy as np
import pytest

from catrobust import diagnostics as dg

LAT = np.arange(30.0, 70.1, 1.0)
LON = np.arange(-60.0, 0.1, 1.0)


def test_vertical_shear_simple_layer():
    # 20 m/s more wind 2 km higher -> 0.01 1/s
    vws = dg.vertical_wind_shear(30.0, 0.0, 10.0, 0.0, 11000.0, 9000.0)
    assert vws == pytest.approx(0.01)


def test_solid_body_rotation_has_no_deformation():
    # u = U cos(phi), v = 0 is a rigid rotation: zero deformation on a sphere.
    u = 30.0 * np.cos(np.deg2rad(LAT))[:, None] * np.ones((1, LON.size))
    v = np.zeros_like(u)
    d = dg.deformation(u, v, LAT, LON)
    # interior points (edges use one-sided differences)
    assert np.abs(d[2:-2, 2:-2]).max() < 1e-9


def test_pure_stretching_is_detected():
    # u = alpha * x near the equator-free mid-latitudes: DST ~ alpha
    alpha = 1e-5
    x = dg.EARTH_RADIUS * np.cos(np.deg2rad(LAT))[:, None] * np.deg2rad(LON)[None, :]
    u = alpha * x
    v = np.zeros_like(u)
    d = dg.deformation(u, v, LAT, LON)
    # metric term u*tan(phi)/a is small compared with alpha here at low |x|
    centre = d[15:25, 25:35]
    assert np.all(np.abs(centre - alpha) / alpha < 0.35)


def test_richardson_stable_layer():
    # isothermal 220 K layer is strongly stable -> large Ri for weak shear
    vws = np.array([0.001])
    ri = dg.richardson(220.0, 220.0, 200.0, 300.0, 11800.0, 9160.0, vws)
    assert ri[0] > 100


def test_compute_all_shapes_and_level_order():
    nt, nlev = 4, 3
    shape = (nt, nlev, LAT.size, LON.size)
    rng = np.random.default_rng(0)
    u = 20 + rng.standard_normal(shape)
    v = rng.standard_normal(shape)
    t = np.broadcast_to(np.array([217.0, 221.0, 229.0])[None, :, None, None], shape)
    z = np.broadcast_to(np.array([11800.0, 10400.0, 9160.0])[None, :, None, None], shape)
    out = dg.compute_all(u, v, t, z, (200, 250, 300), LAT, LON)
    for k in ("VWS", "DEF", "TI1", "RI", "RIINV", "WSPD"):
        assert out[k].shape == (nt, LAT.size, LON.size)
    assert np.all(out["VWS"] >= 0)
    # same answer if the levels are given in another order
    perm = [2, 0, 1]
    out2 = dg.compute_all(u[:, perm], v[:, perm], t[:, perm], z[:, perm],
                          (300, 200, 250), LAT, LON)
    np.testing.assert_allclose(out["TI1"], out2["TI1"])
