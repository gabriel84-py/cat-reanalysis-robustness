"""Experiments E0-E5 on processed diagnostics.

E0  validity     Does 20CRv3 (no aircraft data) track ERA5/JRA-3Q year to year
                 and in space? If not, it cannot serve as a control.
E1  reproduce    ERA5 change 1979-2020 in severe/moderate CAT frequency,
                 compared with the published +55 % / +37 % (Prosser et al. 2023).
E2  extend       Same, over every available ERA5 year.
E3  intercompare Trends 1980-2015 in all three reanalyses (Mann-Kendall with
                 Hamed-Rao correction, Sen slope, block-bootstrap CI).
E4  break        Pettitt test and trend+step regression on the DIFFERENCE of
                 standardized anomalies (with-aircraft minus 20CRv3): common
                 climate variability cancels, an aircraft-era step remains.
E5  sensitivity  E3/E4 repeated over diagnostics, thresholds, sub-boxes and
                 season, with Benjamini-Hochberg control across configurations.
"""
import itertools
import json
from pathlib import Path

import numpy as np

from . import pipeline as pl
from . import stats as st
from .config import (BREAK_YEAR, COMMON_PERIOD, EUROPE, NA_EAST, NA_WEST,
                     NORTH_ATLANTIC, PCT_MOG, PCT_SOG, REPRO_PERIOD,
                     SENSITIVITY_PCTS, WITH_AIRCRAFT)

PUBLISHED = {"MOG": 37.0, "SOG": 55.0}   # Prosser et al. (2023), North Atlantic


def _period(years, vals, period):
    sel = (years >= period[0]) & (years <= period[1])
    return years[sel], vals[sel]


def _detrend(y, t):
    b = np.polyfit(t, y, 1)
    return y - np.polyval(b, t)


def _common(a_years, a_vals, b_years, b_vals, period=None):
    yrs = np.intersect1d(a_years, b_years)
    if period:
        yrs = yrs[(yrs >= period[0]) & (yrs <= period[1])]
    ia = np.searchsorted(a_years, yrs)
    ib = np.searchsorted(b_years, yrs)
    return yrs, a_vals[ia], b_vals[ib]


def series(source, diag="TI1", pct=PCT_SOG, box=NORTH_ATLANTIC, season=None,
           baseline=COMMON_PERIOD):
    yrs, vals, thr = pl.exceedance_series(source, diag, pct, box, baseline, season)
    return yrs, vals


# ----------------------------------------------------------------------- E0
def e0_validity(sources, box=NORTH_ATLANTIC):
    out = {"pairs": {}}
    ref = "20crv3"
    if ref not in sources:
        return {"skipped": "20crv3 not available"}
    vws = {s: pl.box_mean_series(s, "VWS", box) for s in sources}
    mog = {s: series(s, "TI1", PCT_MOG, box) for s in sources}
    maps = {s: pl.frequency_map(s, "TI1", PCT_MOG, box, COMMON_PERIOD) for s in sources}
    for s in sources:
        if s == ref:
            continue
        yrs, a, b = _common(*vws[s], *vws[ref], COMMON_PERIOD)
        r_vws = float(np.corrcoef(_detrend(a, yrs), _detrend(b, yrs))[0, 1])
        yrs, a, b = _common(*mog[s], *mog[ref], COMMON_PERIOD)
        r_mog = float(np.corrcoef(_detrend(a, yrs), _detrend(b, yrs))[0, 1])
        m1, m2 = maps[s].values.ravel(), maps[ref].values.ravel()
        r_map = float(np.corrcoef(m1, m2)[0, 1])
        out["pairs"][f"{s}_vs_{ref}"] = dict(
            r_interannual_shear=r_vws, r_interannual_mog=r_mog, r_spatial_mog=r_map)
    r_min = min(v["r_interannual_shear"] for k, v in out["pairs"].items()
                if k.split("_vs_")[0] in ("era5", "jra3q"))
    out["control_valid"] = bool(r_min >= 0.6)
    out["rule"] = "20CRv3 is a usable control if detrended interannual shear correlation >= 0.6"
    return out


# ----------------------------------------------------------------------- E1/E2
def _change_block(yrs, vals):
    mk = st.mann_kendall(vals, yrs)
    rel = st.relative_change(vals, yrs)
    lo, hi = st.block_bootstrap_ci(vals, yrs, st.relative_change)
    return dict(first_year=int(yrs[0]), last_year=int(yrs[-1]), n_years=int(len(yrs)),
                relative_change_pct=rel, ci90=[lo, hi], mk_p=mk["p"],
                mk_p_uncorrected=st.mann_kendall(vals, yrs, correction=None)["p"])


def e1_reproduce(source="era5", box=NORTH_ATLANTIC):
    out = {}
    for label, pct in (("MOG", PCT_MOG), ("SOG", PCT_SOG)):
        yrs, vals = series(source, "TI1", pct, box)
        yrs, vals = _period(yrs, vals, REPRO_PERIOD)
        if len(yrs) < 10:
            return {"skipped": "not enough ERA5 years in 1979-2020"}
        block = _change_block(yrs, vals)
        block["published_pct"] = PUBLISHED[label]
        out[label] = block
    out["note"] = ("Order-of-magnitude check only: daily means on a 1.5 deg grid and "
                   "one diagnostic, versus hourly 0.25 deg ERA5 and 21 diagnostics in "
                   "the published study.")
    return out


def e2_extend(source="era5", box=NORTH_ATLANTIC):
    out = {}
    for label, pct in (("MOG", PCT_MOG), ("SOG", PCT_SOG)):
        yrs, vals = series(source, "TI1", pct, box)
        out[label] = _change_block(yrs, vals)
        out[label]["change_per_decade_pct_of_mean"] = float(
            100 * st.sen_slope(vals, yrs)[0] * 10 / np.mean(vals))
    return out


# ----------------------------------------------------------------------- E3
def e3_intercompare(sources, box=NORTH_ATLANTIC, diag="TI1", pct=PCT_SOG, season=None):
    out = {}
    for s in sources:
        yrs, vals = series(s, diag, pct, box, season)
        yrs, vals = _period(yrs, vals, COMMON_PERIOD)
        block = _change_block(yrs, vals)
        block["with_aircraft"] = WITH_AIRCRAFT.get(s)
        out[s] = block
    if "20crv3" in out:
        ref = out["20crv3"]["relative_change_pct"]
        for s in out:
            out[s]["ratio_to_20crv3"] = (out[s]["relative_change_pct"] / ref
                                         if ref not in (0, None) else None)
    return out


# ----------------------------------------------------------------------- E4
def _difference(a_src, b_src, diag, pct, box, season):
    ya, va = series(a_src, diag, pct, box, season)
    yb, vb = series(b_src, diag, pct, box, season)
    yrs, a, b = _common(ya, va, yb, vb, COMMON_PERIOD)
    za = st.standardized_anomaly(a, yrs, COMMON_PERIOD)
    zb = st.standardized_anomaly(b, yrs, COMMON_PERIOD)
    return yrs, za, zb, za - zb


def e4_break(sources, box=NORTH_ATLANTIC, diag="TI1", pct=PCT_SOG, season=None):
    out = {"individual": {}, "differences": {}}
    for s in sources:
        yrs, vals = series(s, diag, pct, box, season)
        yrs, vals = _period(yrs, vals, COMMON_PERIOD)
        pt = st.pettitt(vals)
        out["individual"][s] = dict(pettitt_change_year=int(yrs[pt["index"] + 1]),
                                    pettitt_p=pt["p"],
                                    step_1997=st.step_regression(vals, yrs, BREAK_YEAR))
    if "20crv3" not in sources:
        return out
    for s in sources:
        if s == "20crv3":
            continue
        yrs, za, zb, d = _difference(s, "20crv3", diag, pct, box, season)
        pt = st.pettitt(d)
        sr = st.step_regression(d, yrs, BREAK_YEAR)
        mk = st.mann_kendall(d, yrs)
        # share of this dataset's own 1980-2015 change that the step would explain
        ya, va = series(s, diag, pct, box, season)
        ya, va = _period(ya, va, COMMON_PERIOD)
        sd_a = float(np.std(va, ddof=1))
        total = st.sen_slope(va, ya)[0] * (ya[-1] - ya[0])
        share = float(sr["step"] * sd_a / total) if total else None
        out["differences"][f"{s}_minus_20crv3"] = dict(
            step_share_of_own_change=share,
            years=yrs.tolist(), diff=d.tolist(),
            pettitt_change_year=int(yrs[pt["index"] + 1]), pettitt_p=pt["p"],
            step_1997_sd=sr["step"], step_1997_se=sr["step_se"], step_1997_p=sr["p"],
            residual_trend_sd_per_decade=10 * mk["slope"], residual_trend_p=mk["p"])
    diffs = [v for k, v in out["differences"].items() if k.split("_minus_")[0] in ("era5", "jra3q")]
    out["artifact_detected"] = bool(all(v["step_1997_p"] < 0.05 and v["step_1997_sd"] > 0
                                        for v in diffs))
    return out


# ----------------------------------------------------------------------- E5
def e5_sensitivity(sources):
    if "20crv3" not in sources or "era5" not in sources:
        return {"skipped": "needs era5 and 20crv3"}
    configs = list(itertools.product(("TI1", "VWS", "RIINV"), SENSITIVITY_PCTS,
                                     (NORTH_ATLANTIC, NA_WEST, NA_EAST, EUROPE),
                                     (None, "DJF")))
    rows = []
    for diag, pct, box, season in configs:
        try:
            yrs, za, zb, d = _difference("era5", "20crv3", diag, pct, box, season)
            sr = st.step_regression(d, yrs, BREAK_YEAR)
            e3 = e3_intercompare(["era5", "20crv3"], box, diag, pct, season)
            ratio = e3["era5"]["ratio_to_20crv3"]
        except (ValueError, ZeroDivisionError, FloatingPointError):
            continue
        rows.append(dict(diag=diag, pct=pct, box=box.name, season=season or "ALL",
                         step_sd=sr["step"], step_p=sr["p"], trend_ratio_era5_20cr=ratio))
    pvals = np.array([r["step_p"] for r in rows])
    disc = st.fdr_bh(pvals, q=0.05)
    for r, flag in zip(rows, disc):
        r["significant_fdr"] = bool(flag)
    n_pos = sum(1 for r in rows if r["significant_fdr"] and r["step_sd"] > 0)
    return dict(n_configs=len(rows), n_significant_positive_step=n_pos,
                fraction=n_pos / max(len(rows), 1), rows=rows)


# ----------------------------------------------------------------------- run
def run_all(sources, out_dir, tag=""):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = [s for s in sources if pl.available_years(s)]
    res = dict(sources=sources, tag=tag)
    res["E0"] = e0_validity(sources)
    if "era5" in sources:
        res["E1"] = e1_reproduce("era5")
        res["E2"] = e2_extend("era5")
    res["E3"] = e3_intercompare(sources)
    res["E4"] = e4_break(sources)
    res["E5"] = e5_sensitivity(sources)
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, default=float))
    from .figures import make_all
    make_all(res, sources, out_dir, tag)
    (out_dir / "SUMMARY.md").write_text(summary_markdown(res))
    return res


def _fmt(x, nd=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def summary_markdown(res):
    title = "# Results summary" + (f" [{res['tag']}]" if res.get("tag") else "")
    lines = [title, "", f"Sources: {', '.join(res['sources'])}", ""]
    e0 = res.get("E0", {})
    if "pairs" in e0:
        lines += ["## E0 - Is 20CRv3 a valid control?", "",
                  "| pair | r shear (interannual) | r MOG (interannual) | r map |",
                  "|---|---|---|---|"]
        for k, v in e0["pairs"].items():
            lines.append(f"| {k} | {_fmt(v['r_interannual_shear'], 2)} | "
                         f"{_fmt(v['r_interannual_mog'], 2)} | {_fmt(v['r_spatial_mog'], 2)} |")
        lines += ["", f"Control valid: **{e0['control_valid']}** ({e0['rule']})", ""]
    if "E1" in res and "MOG" in res["E1"]:
        lines += ["## E1 - ERA5 reproduction (1979-2020)", "",
                  "| class | change (%) | 90% CI | MK p (corrected) | published |", "|---|---|---|---|---|"]
        for k in ("MOG", "SOG"):
            b = res["E1"][k]
            lines.append(f"| {k} | {_fmt(b['relative_change_pct'])} | "
                         f"[{_fmt(b['ci90'][0])}, {_fmt(b['ci90'][1])}] | {_fmt(b['mk_p'], 3)} | "
                         f"+{b['published_pct']:.0f} |")
        lines += ["", res["E1"]["note"], ""]
    if "E2" in res:
        lines += ["## E2 - ERA5, all available years", ""]
        for k in ("MOG", "SOG"):
            b = res["E2"][k]
            lines.append(f"- {k}: {b['first_year']}-{b['last_year']}, change "
                         f"{_fmt(b['relative_change_pct'])} %, MK p = {_fmt(b['mk_p'], 3)}")
        lines.append("")
    lines += ["## E3 - Trends 1980-2015 (severe-or-greater proxy, TI1 P99.9)", "",
              "| source | aircraft data | change (%) | 90% CI | MK p | ratio to 20CRv3 |",
              "|---|---|---|---|---|---|"]
    for s, b in res["E3"].items():
        lines.append(f"| {s} | {b['with_aircraft']} | {_fmt(b['relative_change_pct'])} | "
                     f"[{_fmt(b['ci90'][0])}, {_fmt(b['ci90'][1])}] | {_fmt(b['mk_p'], 3)} | "
                     f"{_fmt(b.get('ratio_to_20crv3'), 2)} |")
    lines.append("")
    e4 = res["E4"]
    if e4.get("differences"):
        lines += ["## E4 - Break test on the difference series", "",
                  "| difference | Pettitt year | Pettitt p | step 1997 (sd) | step p | step / own change |",
                  "|---|---|---|---|---|---|"]
        for k, v in e4["differences"].items():
            lines.append(f"| {k} | {v['pettitt_change_year']} | {_fmt(v['pettitt_p'], 3)} | "
                         f"{_fmt(v['step_1997_sd'], 2)} +/- {_fmt(v['step_1997_se'], 2)} | "
                         f"{_fmt(v['step_1997_p'], 4)} | {_fmt(v.get('step_share_of_own_change'), 2)} |")
        lines += ["", f"Aircraft-era artifact detected: **{e4['artifact_detected']}**", ""]
    e5 = res.get("E5", {})
    if "rows" in e5:
        lines += ["## E5 - Sensitivity", "",
                  f"{e5['n_significant_positive_step']} of {e5['n_configs']} configurations "
                  f"show a significant positive 1997 step after FDR control "
                  f"({100 * e5['fraction']:.0f} %).", ""]
    return "\n".join(lines)
