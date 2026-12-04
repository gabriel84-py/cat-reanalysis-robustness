import numpy as np
import pytest

from catrobust import stats as st

YEARS = np.arange(1980, 2016)


def test_sen_slope_exact_line():
    y = 3.0 + 0.5 * YEARS
    slope, icpt = st.sen_slope(y, YEARS)
    assert slope == pytest.approx(0.5)
    assert icpt == pytest.approx(3.0)


def test_mann_kendall_detects_strong_trend():
    rng = np.random.default_rng(0)
    y = 0.1 * np.arange(36) + 0.3 * rng.standard_normal(36)
    res = st.mann_kendall(y, YEARS)
    assert res["p"] < 0.001 and res["z"] > 0


def test_mann_kendall_no_trend_on_shuffled_data():
    rng = np.random.default_rng(1)
    hits = sum(st.mann_kendall(rng.standard_normal(36), YEARS)["p"] < 0.05 for _ in range(400))
    assert hits / 400 < 0.10


def test_pettitt_finds_step():
    y = np.r_[np.zeros(17), np.ones(19)] + 0.1 * np.random.default_rng(2).standard_normal(36)
    res = st.pettitt(y)
    assert YEARS[res["index"] + 1] == 1997
    assert res["p"] < 0.01


def test_step_regression_separates_step_from_trend():
    rng = np.random.default_rng(3)
    t = (YEARS - 1980) / 10
    y = 0.4 * t + 1.0 * (YEARS >= 1997) + 0.2 * rng.standard_normal(36)
    res = st.step_regression(y, YEARS, 1997)
    assert res["step"] == pytest.approx(1.0, abs=0.35)
    assert res["p"] < 0.01
    y2 = 0.4 * t + 0.2 * rng.standard_normal(36)
    assert st.step_regression(y2, YEARS, 1997)["p"] > 0.01


def test_relative_change():
    y = np.linspace(100, 155, 36)
    assert st.relative_change(y, YEARS) == pytest.approx(55.0, abs=0.5)


def test_fdr_bh():
    p = np.array([0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216])
    mask = st.fdr_bh(p, q=0.05)
    assert mask.tolist() == [True, True] + [False] * 8


def test_bootstrap_ci_contains_estimate():
    rng = np.random.default_rng(4)
    y = np.linspace(100, 150, 36) + 5 * rng.standard_normal(36)
    est = st.relative_change(y, YEARS)
    lo, hi = st.block_bootstrap_ci(y, YEARS, st.relative_change, n_boot=300)
    assert lo < est < hi
