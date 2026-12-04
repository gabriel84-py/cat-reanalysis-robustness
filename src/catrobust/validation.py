"""Monte Carlo validation of the statistical tests (no reanalysis data needed).

Model for one year t (36 years, 1980-2015):
    a_t = c_t + tau * t + delta * H(t >= 1997) + e_a,t   (reanalysis with aircraft)
    b_t = c_t + tau * t                        + e_b,t   (20CRv3-like control)
c_t: shared climate variability, AR(1) with lag-1 correlation PHI, unit variance.
e:   dataset-specific error, white, standard deviation SIGMA_E.
All quantities are in units of the interannual standard deviation of c.

Questions answered:
  V1  Without any trend, how often does Mann-Kendall wrongly report one,
      without correction, with Hamed-Rao, and with the AR(1) correction?
      (should be ~5 %)
  V2  How large must an aircraft-era step be to be detected 80 % of the time,
      on a single series versus on the difference a - b?
  V3  If such a step exists, by how much does it inflate the apparent trend?
"""
import json
from pathlib import Path

import numpy as np

from . import stats as st

YEARS = np.arange(1980, 2016)
BREAK = 1997
PHI = 0.3
SIGMA_E = 0.35
N_SIM = 1000


def _ar1(rng, n, phi):
    x = np.empty(n)
    x[0] = rng.standard_normal()
    for i in range(1, n):
        x[i] = phi * x[i - 1] + np.sqrt(1 - phi ** 2) * rng.standard_normal()
    return x


def _pair(rng, tau, delta, phi=PHI, sigma_e=SIGMA_E):
    n = len(YEARS)
    c = _ar1(rng, n, phi)
    t = (YEARS - YEARS[0]) / 10.0                    # decades
    h = (YEARS >= BREAK).astype(float)
    a = c + tau * t + delta * h + sigma_e * rng.standard_normal(n)
    b = c + tau * t + sigma_e * rng.standard_normal(n)
    return a, b


def v1_false_positives(phi_values=(0.0, 0.3, 0.5), n_sim=N_SIM, seed=1):
    rng = np.random.default_rng(seed)
    out = {}
    for phi in phi_values:
        fp = dict(classic=0, hamed_rao=0, ar1=0)
        for _ in range(n_sim):
            a = _ar1(rng, len(YEARS), phi)
            fp["classic"] += st.mann_kendall(a, YEARS, correction=None)["p"] < 0.05
            fp["hamed_rao"] += st.mann_kendall(a, YEARS, correction="hamed_rao")["p"] < 0.05
            fp["ar1"] += st.mann_kendall(a, YEARS, correction="ar1")["p"] < 0.05
        out[str(phi)] = {k: v / n_sim for k, v in fp.items()}
    return out


def v2_power(deltas=np.round(np.arange(0.0, 1.61, 0.2), 2), tau=0.4, n_sim=N_SIM, seed=2):
    rng = np.random.default_rng(seed)
    rows = []
    for delta in deltas:
        hit_single = hit_diff = hit_pett = 0
        for _ in range(n_sim):
            a, b = _pair(rng, tau, delta)
            hit_single += st.step_regression(a, YEARS, BREAK)["p"] < 0.05
            d = a - b
            hit_diff += st.step_regression(d, YEARS, BREAK)["p"] < 0.05
            pt = st.pettitt(d)
            hit_pett += (pt["p"] < 0.05) and abs(YEARS[pt["index"] + 1] - BREAK) <= 3
        rows.append(dict(delta_sd=float(delta), power_single=hit_single / n_sim,
                         power_difference=hit_diff / n_sim,
                         power_pettitt_difference=hit_pett / n_sim))
    return rows


def min_detectable(rows, key, level=0.8):
    for r in rows:
        if r["delta_sd"] > 0 and r[key] >= level:
            return r["delta_sd"]
    return None


def v3_trend_inflation(deltas=(0.0, 0.25, 0.5, 1.0), tau=0.4, n_sim=N_SIM, seed=3):
    rng = np.random.default_rng(seed)
    out = []
    for delta in deltas:
        slopes = []
        for _ in range(n_sim):
            a, _ = _pair(rng, tau, delta)
            slopes.append(st.sen_slope(a, (YEARS - YEARS[0]) / 10.0)[0])
        out.append(dict(delta_sd=float(delta), true_trend=tau,
                        mean_estimated_trend=float(np.mean(slopes)),
                        inflation_pct=float(100 * (np.mean(slopes) / tau - 1))))
    return out


def run(out_dir, n_sim=N_SIM):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = dict(setup=dict(years=[int(YEARS[0]), int(YEARS[-1])], break_year=BREAK, phi=PHI,
                          sigma_e=SIGMA_E, n_sim=n_sim, units="sd of interannual variability"))
    res["V1_false_positive_rate"] = v1_false_positives(n_sim=n_sim)
    rows = v2_power(n_sim=n_sim)
    res["V2_power"] = rows
    res["V2_min_detectable_step_80pct"] = dict(
        single_series=min_detectable(rows, "power_single"),
        difference_series=min_detectable(rows, "power_difference"),
        pettitt_on_difference=min_detectable(rows, "power_pettitt_difference"))
    res["V3_trend_inflation"] = v3_trend_inflation(n_sim=n_sim)
    (out_dir / "validation.json").write_text(json.dumps(res, indent=2))
    _figure(res, out_dir / "fig_validation_power.png")
    return res


def _figure(res, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = res["V2_power"]
    d = [r["delta_sd"] for r in rows]
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.plot(d, [r["power_single"] for r in rows], "o-", color="#8C8C8C",
            label="step test on ERA5 alone")
    ax.plot(d, [r["power_difference"] for r in rows], "o-", color="#E8401C",
            label="step test on ERA5 minus 20CRv3")
    ax.plot(d, [r["power_pettitt_difference"] for r in rows], "s--", color="#111111",
            label="Pettitt on difference (year +/- 3)")
    ax.axhline(0.8, color="#BBBBBB", lw=0.8, ls=":")
    ax.axhline(0.05, color="#BBBBBB", lw=0.8, ls=":")
    ax.set_xlabel("size of the aircraft-era step (sd of interannual variability)")
    ax.set_ylabel("detection rate")
    ax.set_title("Why we compare against 20CRv3: detection power", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
