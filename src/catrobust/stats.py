"""Statistics for short, autocorrelated climate series (numpy/scipy only).

Implemented from the original papers so that every number in the study can be
traced to a few lines of code:
    Mann-Kendall trend test with the Hamed and Rao (1998) variance correction
    Sen (1968) slope
    Pettitt (1979) change-point test
    Trend-plus-step regression with an F-test and AR(1) effective sample size
    Moving-block bootstrap confidence intervals (Kuensch 1989)
    Benjamini-Hochberg (1995) false discovery rate control
"""
import numpy as np
from scipy import stats as sps


def sen_slope(y, t=None):
    """Median of pairwise slopes, and the matching intercept (Sen 1968)."""
    y = np.asarray(y, float)
    t = np.arange(len(y), dtype=float) if t is None else np.asarray(t, float)
    i, j = np.triu_indices(len(y), k=1)
    slope = np.median((y[j] - y[i]) / (t[j] - t[i]))
    intercept = np.median(y - slope * t)
    return slope, intercept


def _mk_s(y):
    i, j = np.triu_indices(len(y), k=1)
    return np.sign(y[j] - y[i]).sum()


def _mk_var(y):
    n = len(y)
    _, counts = np.unique(y, return_counts=True)
    ties = (counts * (counts - 1) * (2 * counts + 5)).sum()
    return (n * (n - 1) * (2 * n + 5) - ties) / 18.0


def mann_kendall(y, t=None, correction="ar1", alpha_acf=0.05):
    """Mann-Kendall test. Returns dict(s, z, p, slope, intercept, n_ratio).

    correction="ar1" (default): inflates Var(S) by the AR(1) variance factor
        n/n* = 1 + 2 sum_k (1 - k/n) r1^k, with r1 the lag-1 autocorrelation of
        the Sen-detrended series, bias-corrected (r1 n + 1)/(n - 4) and clipped
        to [0, 0.95] so the test is never made LESS conservative. Our Monte
        Carlo (python -m catrobust validate) shows it keeps the false-alarm rate
        closest to 5 % for 36-year series.
    correction="hamed_rao": Hamed and Rao (1998), significant rank lags only.
        Found to be anti-conservative for n = 36 (about 8-9 % false alarms
        even for white noise), kept for comparison.
    correction=None: classical test (assumes independent years).
    """
    y = np.asarray(y, float)
    n = len(y)
    t = np.arange(n, dtype=float) if t is None else np.asarray(t, float)
    s = _mk_s(y)
    var_s = _mk_var(y)
    slope, intercept = sen_slope(y, t)
    n_ratio = 1.0
    if correction == "ar1" and n > 5:
        resid = y - slope * t
        resid = resid - resid.mean()
        r1 = (resid[:-1] * resid[1:]).sum() / (resid ** 2).sum()
        r1 = (r1 * n + 1.0) / (n - 4.0)
        r1 = min(max(r1, 0.0), 0.95)
        k = np.arange(1, n)
        n_ratio = 1.0 + 2.0 * np.sum((1.0 - k / n) * r1 ** k)
        var_s = var_s * n_ratio
    elif correction == "hamed_rao" and n > 3:
        resid = y - slope * t
        r = sps.rankdata(resid)
        r = r - r.mean()
        denom = (r ** 2).sum()
        crit = sps.norm.ppf(1 - alpha_acf / 2) / np.sqrt(n)
        acc = 0.0
        for k in range(1, n - 2):
            rk = (r[:-k] * r[k:]).sum() / denom
            if abs(rk) > crit:
                acc += (n - k) * (n - k - 1) * (n - k - 2) * rk
        n_ratio = 1.0 + 2.0 / (n * (n - 1) * (n - 2)) * acc
        n_ratio = max(n_ratio, 1e-6)
        var_s = var_s * n_ratio
    if s > 0:
        z = (s - 1) / np.sqrt(var_s)
    elif s < 0:
        z = (s + 1) / np.sqrt(var_s)
    else:
        z = 0.0
    p = 2 * (1 - sps.norm.cdf(abs(z)))
    return dict(s=float(s), z=float(z), p=float(p), slope=float(slope),
                intercept=float(intercept), n_ratio=float(n_ratio))


def pettitt(y):
    """Pettitt change-point test. Returns dict(k, index, p).

    `index` is the position of the last point BEFORE the change, so the new
    regime starts at index + 1. p uses the usual asymptotic approximation.
    """
    y = np.asarray(y, float)
    n = len(y)
    sgn = np.sign(y[None, :] - y[:, None])          # sgn[i, j] = sign(y_j - y_i)
    u = np.array([sgn[: k + 1, k + 1:].sum() for k in range(n - 1)])
    idx = int(np.argmax(np.abs(u)))
    k_stat = float(np.abs(u[idx]))
    p = min(1.0, 2.0 * np.exp(-6.0 * k_stat ** 2 / (n ** 3 + n ** 2)))
    return dict(k=k_stat, index=idx, p=float(p))


def lag1_autocorr(x):
    x = np.asarray(x, float) - np.mean(x)
    return float((x[:-1] * x[1:]).sum() / (x ** 2).sum())


def step_regression(y, years, break_year):
    """Fit y = a + b*t + c*H(t >= break_year) and test c != 0.

    The F-test uses an effective number of residual degrees of freedom based
    on the lag-1 autocorrelation of the residuals (Bretherton et al. 1999),
    which is conservative for red-noise series.
    Returns dict(step, step_se, p, trend, trend_with_step, r1).
    """
    y = np.asarray(y, float)
    t = np.asarray(years, float)
    tc = t - t.mean()
    h = (t >= break_year).astype(float)
    x_full = np.column_stack([np.ones_like(t), tc, h])
    x_red = np.column_stack([np.ones_like(t), tc])
    beta_full, *_ = np.linalg.lstsq(x_full, y, rcond=None)
    beta_red, *_ = np.linalg.lstsq(x_red, y, rcond=None)
    res_full = y - x_full @ beta_full
    res_red = y - x_red @ beta_red
    n = len(y)
    r1 = lag1_autocorr(res_full)
    r1c = min(max(r1, 0.0), 0.9)
    n_eff = n * (1 - r1c) / (1 + r1c)
    df_full = max(n_eff - 3, 1.0)
    rss_full = (res_full ** 2).sum()
    rss_red = (res_red ** 2).sum()
    f = (rss_red - rss_full) / (rss_full / df_full)
    p = float(1 - sps.f.cdf(f, 1, df_full))
    sigma2 = rss_full / df_full
    cov = sigma2 * np.linalg.inv(x_full.T @ x_full)
    return dict(step=float(beta_full[2]), step_se=float(np.sqrt(cov[2, 2])), p=p,
                trend=float(beta_red[1]), trend_with_step=float(beta_full[1]),
                r1=float(r1))


def relative_change(y, years):
    """Change over the period along the Sen line, in % of the fitted start value."""
    slope, intercept = sen_slope(y, years)
    start = intercept + slope * years[0]
    end = intercept + slope * years[-1]
    if start == 0:
        return float("nan")
    return float(100.0 * (end - start) / abs(start))


def block_bootstrap_ci(y, years, stat_fn, n_boot=2000, block=4, ci=0.90, seed=0):
    """Moving-block bootstrap of a statistic of (y, years) around its trend.

    Residuals from the Sen line are resampled in blocks (keeping short-range
    autocorrelation), added back to the fitted line, and stat_fn is recomputed.
    """
    rng = np.random.default_rng(seed)
    y = np.asarray(y, float)
    years = np.asarray(years, float)
    slope, intercept = sen_slope(y, years)
    fit = intercept + slope * years
    resid = y - fit
    n = len(y)
    n_blocks = int(np.ceil(n / block))
    out = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n - block + 1, n_blocks)
        sample = np.concatenate([resid[s:s + block] for s in starts])[:n]
        out[b] = stat_fn(fit + sample, years)
    lo, hi = np.nanpercentile(out, [50 * (1 - ci), 50 * (1 + ci)])
    return float(lo), float(hi)


def fdr_bh(pvals, q=0.05):
    """Benjamini-Hochberg: boolean mask of discoveries at FDR level q."""
    p = np.asarray(pvals, float)
    flat = p.ravel()
    order = np.argsort(flat)
    m = np.sum(np.isfinite(flat))
    thresh = q * (np.arange(1, len(flat) + 1)) / max(m, 1)
    passed = flat[order] <= thresh
    k = np.max(np.nonzero(passed)[0]) + 1 if passed.any() else 0
    mask = np.zeros(len(flat), bool)
    mask[order[:k]] = True
    return mask.reshape(p.shape)


def standardized_anomaly(y, years, baseline):
    """(y - mean) / std over the baseline years."""
    y = np.asarray(y, float)
    years = np.asarray(years)
    sel = (years >= baseline[0]) & (years <= baseline[1])
    mu, sd = y[sel].mean(), y[sel].std(ddof=1)
    return (y - mu) / sd
