"""End-to-end smoke test on a few synthetic years (fast)."""
import numpy as np

from catrobust import pipeline as pl
from catrobust.config import NORTH_ATLANTIC
from catrobust.data import common
from catrobust.data.synthetic import make_year


def test_pipeline_runs_on_synthetic_years(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(common, "PROCESSED_DIR", tmp_path / "processed")
    pl.clear_cache()
    for y in (1995, 1996, 1997, 1998):
        common.save_year(make_year("era5", y), "era5", y)
    pl.process_source("era5")
    assert pl.available_years("era5") == [1995, 1996, 1997, 1998]
    yrs, freq, thr = pl.exceedance_series("era5", "TI1", 99.0, NORTH_ATLANTIC, (1995, 1998))
    assert len(freq) == 4 and thr > 0
    # by construction about 1 % of baseline point-days exceed the P99
    assert 0.5 < np.mean(freq) < 1.5
    pl.clear_cache()
