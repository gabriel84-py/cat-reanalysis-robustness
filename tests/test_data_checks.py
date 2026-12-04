"""The 20CRv3 plausibility check must catch silently truncated replies."""
import numpy as np

from catrobust.data.cr20v3 import valid


def _field(base, n=10):
    """Smooth, realistic-looking field: a gentle gradient plus small noise."""
    rng = np.random.default_rng(0)
    grad = np.linspace(-5, 5, 30, dtype="float32")
    return (base + grad + rng.normal(0, 0.5, size=(n, 3, 20, 30))).astype("float32")


def test_good_fields_pass():
    assert valid("air", _field(220.0))
    assert valid("hgt", _field(10000.0))
    assert valid("uwnd", _field(10.0))


def test_zero_padded_days_fail():
    t = _field(220.0)
    t[-3:] = 0.0          # truncated reply padded with zeros
    assert not valid("air", t)
    u = _field(10.0)
    u[4] = 0.0            # one flat day (zero wind everywhere) is not physical
    assert not valid("uwnd", u)


def test_garbage_values_fail():
    z = _field(10000.0)
    z[2, 0, 0, 0] = 4e27
    assert not valid("hgt", z)


def test_scrambled_in_range_values_fail():
    v = np.zeros((5, 3, 20, 30), "float32") + np.linspace(-10, 10, 30, dtype="float32")
    v[2, 1, 5:7, 10:12] = 120.0   # in range, but a 110 m/s jump between neighbours
    assert not valid("vwnd", v)
