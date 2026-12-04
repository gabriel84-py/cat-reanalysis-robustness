"""Figures in the project style: white background, black/grey, one accent."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import pipeline as pl  # noqa: E402
from . import stats as st  # noqa: E402
from .config import BREAK_YEAR, COMMON_PERIOD, NORTH_ATLANTIC, PCT_MOG, PCT_SOG  # noqa: E402

ACCENT = "#E8401C"
COLORS = {"era5": "#111111", "jra3q": "#8C8C8C", "20crv3": ACCENT,
          "era5_on_jra3q_days": "#5B8DB8"}
LABELS = {"era5": "ERA5 (with aircraft)", "jra3q": "JRA-3Q (with aircraft)",
          "20crv3": "20CRv3 (surface pressure only)",
          "era5_on_jra3q_days": "ERA5 on JRA-3Q sample days"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#444444", "figure.dpi": 150,
})


def fig_series(sources, out, tag=""):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True)
    for ax, (label, pct) in zip(axes, (("MOG proxy (TI1 > P99)", PCT_MOG),
                                       ("SOG proxy (TI1 > P99.9)", PCT_SOG))):
        for s in sources:
            yrs, vals, _ = pl.exceedance_series(s, "TI1", pct, NORTH_ATLANTIC, COMMON_PERIOD)
            base = vals[(yrs >= COMMON_PERIOD[0]) & (yrs <= COMMON_PERIOD[1])].mean()
            rel = 100 * (vals / base - 1)
            ax.plot(yrs, rel, color=COLORS.get(s, "k"), lw=1.6, label=LABELS.get(s, s))
            slope, icpt = st.sen_slope(rel, yrs)
            ax.plot(yrs, icpt + slope * yrs, color=COLORS.get(s, "k"), lw=0.8, ls="--")
        ax.axvline(BREAK_YEAR, color="#BBBBBB", lw=0.8, ls=":")
        ax.set_title(label, loc="left", fontsize=10)
        ax.set_ylabel("% vs 1980-2015 mean")
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("North Atlantic clear-air turbulence frequency" + (f"  [{tag}]" if tag else ""),
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def fig_difference(res, out, tag=""):
    diffs = res["E4"].get("differences", {})
    if not diffs:
        return
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for k, v in diffs.items():
        src = k.split("_minus_")[0]
        yrs, d = np.array(v["years"]), np.array(v["diff"])
        ax.plot(yrs, d, "o-", ms=3, lw=1.2, color=COLORS.get(src, "k"),
                label=f"{LABELS.get(src, src).split(' (')[0]} minus 20CRv3 (step {v['step_1997_sd']:+.2f} sd, "
                      f"p = {v['step_1997_p']:.3g})")
        pre, post = yrs < BREAK_YEAR, yrs >= BREAK_YEAR
        ax.hlines([d[pre].mean(), d[post].mean()], [yrs[pre][0], BREAK_YEAR],
                  [BREAK_YEAR, yrs[post][-1]], color=COLORS.get(src, "k"), lw=2.5, alpha=0.35)
    ax.axvline(BREAK_YEAR, color=ACCENT, lw=1, ls="--")
    ax.axhline(0, color="#CCCCCC", lw=0.8)
    ax.set_ylabel("difference of standardized anomalies (sd)")
    ax.set_title("A ramp in climate cancels out; an aircraft-era step does not"
                 + (f"  [{tag}]" if tag else ""), loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def fig_maps(sources, out):
    n = len(sources)
    fig, axes = plt.subplots(1, n, figsize=(4.2 * n, 3.0), squeeze=False)
    for ax, s in zip(axes[0], sources):
        m = pl.frequency_map(s, "TI1", PCT_MOG, NORTH_ATLANTIC, COMMON_PERIOD)
        im = ax.pcolormesh(m["lon"], m["lat"], m, cmap="Reds", shading="auto")
        b = NORTH_ATLANTIC
        ax.plot([b.lon_min, b.lon_max, b.lon_max, b.lon_min, b.lon_min],
                [b.lat_min, b.lat_min, b.lat_max, b.lat_max, b.lat_min], color="k", lw=0.8)
        ax.set_title(LABELS.get(s, s), fontsize=9, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.8, label="% of days > P99")
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def fig_sensitivity(res, out):
    rows = res.get("E5", {}).get("rows", [])
    if not rows:
        return
    labels = [f"{r['diag']} P{r['pct']:g} {r['box']} {r['season']}" for r in rows]
    steps = np.array([r["step_sd"] for r in rows])
    sig = np.array([r["significant_fdr"] for r in rows])
    order = np.argsort(steps)
    fig, ax = plt.subplots(figsize=(7, max(4, 0.13 * len(rows))))
    ax.barh(np.arange(len(rows)), steps[order],
            color=[ACCENT if sig[i] else "#BBBBBB" for i in order])
    ax.set_yticks(np.arange(len(rows)))
    ax.set_yticklabels([labels[i] for i in order], fontsize=5)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_xlabel("1997 step in ERA5 minus 20CRv3 (sd); red = significant after FDR")
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def make_all(res, sources, out_dir, tag=""):
    out_dir = Path(out_dir)
    fig_series(sources, out_dir / "fig1_series.png", tag)
    fig_difference(res, out_dir / "fig2_difference_break.png", tag)
    fig_maps(sources, out_dir / "fig3_maps.png")
    fig_sensitivity(res, out_dir / "fig4_sensitivity.png")
