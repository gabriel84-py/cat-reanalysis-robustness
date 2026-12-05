# Is the rise in clear-air turbulence real, or partly an artifact of aircraft data?

**A three-reanalysis robustness test of North Atlantic clear-air turbulence (CAT) trends.**

Gabriel Jean Vermeille and Timothe Jaga--Bouhamouche
Lycee Jean-Vilar, Villeneuve-les-Avignon, France

> **Status (5 December 2026):** complete run on real data. ERA5 1979-2022,
> JRA-3Q 1980-2015 and all 36 years of 20CRv3 (1980-2015), each checked day
> by day. Results in `results/real/`.

---

## The question

Reanalyses such as ERA5 suggest that severe clear-air turbulence over the North
Atlantic became about 55 % more frequent between 1979 and 2020 (Prosser et al.,
2023). A reanalysis is a weather model constrained by observations, and the
number of observations changed a lot over that period: from the late 1990s,
thousands of airliners started reporting wind and temperature automatically
(AMDAR), right at cruise altitude. A sharper view of the jet stream can raise
diagnosed shear and turbulence without any change in the real atmosphere
(a concern raised by Tenenbaum et al., 2022).

**We test this with a control that cannot see aircraft data:** 20CRv3, a
reanalysis that assimilates only surface pressure. If the trend is a climate
signal, it should appear in all reanalyses as a smooth ramp. If part of it
comes from aircraft data, ERA5 and JRA-3Q should show a step around 1997 that
20CRv3 does not.

## Method in one picture

```
ERA5 (aircraft) ----\
JRA-3Q (aircraft) ---+--> daily u, v, T, z at 200/250/300 hPa --> common 1.5 deg grid
20CRv3 (no aircraft)/                                              |
                                                                   v
          CAT diagnostics at 250 hPa: vertical shear (VWS), deformation,
          Ellrod TI1 = VWS x DEF, inverse Richardson number
                                                                   |
                                                                   v
     % of North Atlantic point-days above each dataset's own P99 / P99.9
                                                                   |
                                                                   v
   E0 validity | E1-E2 ERA5 trend | E3 trends in all three | E4 step in the
   DIFFERENCE (aircraft minus no-aircraft) | E5 sensitivity with FDR control
```

The key idea is **E4**: shared climate variability (NAO, El Nino...) and the
shared climate trend cancel in the difference of standardized anomalies,
while an aircraft-era step does not.

## Experiments

| id | question | test |
|----|----------|------|
| V1-V3 | Do the statistical tests behave on 36-year series? | Monte Carlo (no data) |
| E0 | Does 20CRv3 track ERA5 well enough to be a control? | detrended interannual and spatial correlations |
| E1 | Do we recover the order of magnitude of the published ERA5 trend? | Sen slope, Mann-Kendall (AR(1)-corrected), block bootstrap |
| E2 | Does the ERA5 trend continue to the last available year? | same |
| E3 | Are trends 1980-2015 similar in all three reanalyses? | same, ratio to 20CRv3 |
| E4 | Is there a 1997 step in ERA5/JRA-3Q minus 20CRv3? | Pettitt test, trend+step regression |
| E5 | Does the E4 answer survive other diagnostics, thresholds, regions, seasons? | 96 configurations, Benjamini-Hochberg FDR |

## Results on real data

All numbers come from `results/real/results.json` (produced by
`python -m catrobust experiments`). TI1 = Ellrod index; MOG proxy = days
above each dataset's own 99th percentile, SOG proxy = above the 99.9th;
North Atlantic box 40-70N, 70W-10W; 90 % block-bootstrap intervals;
Mann-Kendall p-values with the AR(1) correction.

**E1 - Do we reproduce the published ERA5 trend? Yes for the severe class.**

| ERA5, 1979-2020 | our change | 90 % CI | MK p | published (Prosser et al. 2023) |
|---|---|---|---|---|
| SOG proxy (TI1 > P99.9) | +48 % | [+20, +88] | 0.022 | +55 % |
| MOG proxy (TI1 > P99) | +12 % | [+2, +25] | 0.12 | +37 % |

With daily means on a 1.5 deg grid and a single diagnostic we recover the
severe-turbulence increase (the published value lies inside our interval); the
moderate class rises less than published.

**E2 - Extended to 2022:** SOG +35 % [+8, +71] (p = 0.12), MOG +6 %
[-4, +17] (p = 0.45). The 2016-2022 years are on average 7 % below 2009-2015,
so the trend weakens when the series is extended.

**E3 - Trends 1980-2015, SOG proxy: weaker without aircraft data.**

| dataset | aircraft data | change | 90 % CI | MK p |
|---|---|---|---|---|
| ERA5 | yes | +39 % | [+12, +77] | 0.087 |
| JRA-3Q (00 UTC, every 6th day) | yes | +52 % | [+11, +112] | 0.093 |
| ERA5 on the same days as JRA-3Q | yes | +55 % | [+20, +100] | 0.11 |
| **20CRv3** | **no** | **+15 %** | **[-11, +52]** | **0.57** |

The two reanalyses that assimilate aircraft reports agree on a 40-50 % rise;
the surface-pressure-only reanalysis shows a rise about three times smaller
that is not distinguishable from zero. For the MOG proxy: ERA5 +11 %, JRA-3Q
+15 %, 20CRv3 -3 %. The intervals overlap, so the difference itself is not
significant. Sub-sampling ERA5 like JRA-3Q moves its trend from +39 % to
+55 %: sampling alone shifts a 36-year trend by about 15 points.

**E4 - Is there a step in 1997? No.**

| difference series | step in 1997 | p | trend left after the step |
|---|---|---|---|
| ERA5 minus 20CRv3 | +0.41 +/- 0.53 sd | 0.45 | +0.14 sd/decade, p = 0.28 |
| JRA-3Q minus 20CRv3 | -0.11 +/- 1.03 sd | 0.92 | +0.33 sd/decade, p = 0.17 |

Pettitt tests find no significant change point either (p >= 0.47).

**E5 - Sensitivity:** 0 of 96 configurations (3 diagnostics x 4 percentiles
x 4 regions x 2 seasons) show a significant positive 1997 step after
Benjamini-Hochberg control; the median step is +0.05 sd.

**E0 - Is 20CRv3 a valid control? Not by our pre-registered rule.**
Detrended year-to-year correlation of box-mean shear with ERA5: r = 0.54
(JRA-3Q: 0.45), below the 0.60 threshold set in advance. The MOG frequency
tracks ERA5 well (r = 0.77) and the turbulence maps agree (r = 0.70-0.73).
The ensemble-mean 20CRv3 is smoother: its box-mean shear is 27 % lower than
ERA5's.

### What it means

1. **No sign of an abrupt aircraft-data artifact.** If the arrival of AMDAR
   reports had created the trend, the difference between reanalyses would
   jump around 1997. It does not, in any of 96 configurations.
2. **But the rise is three times weaker in the reanalysis that never sees an
   aircraft** (+15 %, not significant, versus +39 to +52 %). Two readings fit:
   a gradual influence of the growing observing system (no step, a slow
   divergence), or a real upper-level change that a surface-pressure-only
   ensemble mean cannot capture. The divergence trend is itself not
   significant (p = 0.17-0.28), so the data cannot decide.
3. **Pre-registered verdict: inconclusive on H1.** The control fails its
   validity test (r = 0.54 < 0.60), so we do not claim either an artifact or
   its absence. What we can say: the reported ERA5 increase is reproducible,
   it is not an abrupt 1997 artifact, and its size depends strongly on which
   reanalysis is used.
4. **Lesson on small samples.** A preliminary run with only 14 valid 20CRv3
   years gave +58 % for the control and suggested the opposite conclusion.
   With all 36 years it is +15 %. This is why the protocol fixed the period in
   advance and why we waited for the complete record.

Figures: `results/real/fig1_series.png` (time series),
`fig2_difference_break.png` (E4), `fig3_maps.png` (where turbulence occurs),
`fig4_sensitivity.png` (E5).

### Data quality checks (lessons learned)

- The NOAA PSL OPeNDAP server sometimes returns **truncated replies padded
  with zeros or scrambled numbers without any error**. 13 of the first 27
  downloaded 20CRv3 years were affected (temperatures of 0 K, 120 m/s jumps between
  neighbouring grid points). `cr20v3.valid()` now checks every day for range,
  flat fields and neighbour jumps, and `repair-20crv3` re-downloads only the
  bad slices. Unit tests cover these cases.
- ERA5 and JRA-3Q passed the same checks for every year.

## Methods validation (no real data)

All numbers below come from `python -m catrobust validate` and
`python -m catrobust synthetic` and are stored in `results/`.

**V1 - false alarms of the Mann-Kendall trend test** (no trend in the data,
36 years, 2000 simulations; nominal rate 5 %):

| lag-1 autocorrelation | classical MK | Hamed-Rao (1998) | AR(1)-corrected (used here) |
|---|---|---|---|
| 0.0 | 5.1 % | 10.8 % | 4.3 % |
| 0.3 | 13.1 % | 17.2 % | 5.8 % |
| 0.5 | 22.5 % | 19.4 % | 6.3 % |

The widely used Hamed-Rao correction is too permissive for series this short;
we use a bias-corrected AR(1) variance correction instead.

**V2 - smallest detectable aircraft-era step** (80 % detection, in standard
deviations of interannual variability):

| test | detectable step | false alarm rate |
|---|---|---|
| step regression on ERA5 alone | not reached (46 % at 1.6 sd) | 7.5 % |
| step regression on ERA5 minus 20CRv3 | 1.0 sd | 4.6 % |
| Pettitt test on ERA5 minus 20CRv3 (date within 3 years) | 0.8 sd | 1.5 % |

Comparing against a no-aircraft control makes the test several times more
sensitive.

**V3 - why it matters:** a step of only 0.5 sd in 1997 inflates an estimated
36-year trend by about 50 % (1.0 sd: about 100 %).

**Synthetic end-to-end test** (three fake reanalyses observing the same
synthetic atmosphere; the truth is known):

| run | ratio of SOG trend to 20CRv3 (ERA5 / JRA-3Q) | 1997 step in difference | E5 configurations flagged |
|---|---|---|---|
| with a hidden 1997 artifact | 2.76 / 4.17 | +0.67 sd (p = 0.003) / +0.50 sd (p = 0.03); Pettitt dates 1996 | 69 / 96 |
| negative control, no artifact | 1.01 / 1.18 | +0.18 sd (p = 0.36) / +0.02 sd (p = 0.92) | 0 / 96 |

The pipeline finds the artifact when it exists and does not invent one when it
does not. See `docs/RESULTS.md` for details and figures.

## Install

```bash
git clone https://github.com/gabriel84-py/cat-reanalysis-robustness.git
cd cat-reanalysis-robustness
python -m pip install -e ".[all]"
python -m pytest                       # 18 tests, a few seconds
python -m catrobust validate           # Monte Carlo, ~10 s
python -m catrobust synthetic --clean  # full pipeline on known-truth data, ~2 min
```

## Run on real data

You need a normal internet connection (a laptop at home, or Google Colab:
`notebooks/run_on_colab.ipynb`). Everything is free and needs no account.

```bash
bash scripts/run_real.sh          # everything, from scratch (a few hours)
bash scripts/finish_20crv3.sh     # only finish 20CRv3, then rerun the experiments
```

Step by step:

1. **ERA5** from the public WeatherBench2 copy (1959 to January 2023, 1.5 deg):
   `python -m catrobust download era5 --start 1979 --end 2022` (~45 s a year).
   For later years use `--backend cds` with a Copernicus account.
2. **20CRv3** (NOAA PSL OPeNDAP):
   `python -m catrobust download 20crv3 --start 1980 --end 2015`, then
   `python -m catrobust repair-20crv3` (re-fetches any truncated slice).
3. **JRA-3Q** (NSF NCAR GDEX, byte ranges read through the Kerchunk index):
   `python -m catrobust download jra3q --start 1980 --end 2015` (~1 min a
   year; 00 UTC every 6th day, see PROTOCOL.md).
4. `python -m catrobust process era5 jra3q 20crv3`
5. `python -m catrobust experiments --out results/real`

## Limitations (known before seeing real data)

- Daily means on a 1.5 deg grid smooth the jet; absolute values are lower than
  in hourly 0.25 deg ERA5. Percentile thresholds make datasets comparable, but
  E1 is only an order-of-magnitude comparison with the published +55 %.
- The 20CRv3 daily files are ensemble means (smoother than one member). E0
  checks whether it still tracks ERA5; if it does not, the control is invalid
  and we say so.
- One region (North Atlantic) and four diagnostics; published studies use up
  to 21 diagnostics.
- JRA-3Q is sub-sampled (00 UTC every 6th day) to keep the download to
  about 200 MB; the matched ERA5 control shows what this does to a trend.
- The 20CRv3 files are ensemble means; they track ERA5's year-to-year shear
  only partly (r = 0.54). Individual ensemble members would be a better
  control and are the natural next step.

## Repository layout

```
src/catrobust/   diagnostics.py  stats.py  pipeline.py  experiments.py
                 validation.py   figures.py  cli.py  config.py
                 data/ era5.py jra3q.py cr20v3.py synthetic.py common.py
tests/           unit tests (diagnostics, statistics, pipeline, data checks)
results/         real/, validation/, synthetic/, synthetic_null/
docs/            PROTOCOL.md, RESULTS.md
notebooks/       run_on_colab.ipynb
demo/            3D visualisation of the diagnostics on an idealised jet
```

## Data credits

- ERA5: Hersbach et al. (2020), QJRMS 146, 1999-2049; Copernicus Climate
  Change Service. Generated using Copernicus Climate Change Service information.
- JRA-3Q: Kosaka et al. (2024), J. Meteor. Soc. Japan 102, 49-109; distributed
  by NSF NCAR GDEX (dataset d640000).
- 20CRv3: Slivinski et al. (2019), QJRMS 145, 2876-2908; NOAA PSL.

## Key references

- Prosser, M. C., Williams, P. D., Marlton, G. J., Harrison, R. G. (2023).
  Evidence for large increases in clear-air turbulence over the past four
  decades. Geophysical Research Letters 50, e2023GL103814.
- Tenenbaum, J., Williams, P. D., et al. (2022). Aircraft observations and
  reanalysis depictions of trends in the North Atlantic winter jet stream wind
  speeds and turbulence. QJRMS 148, 2927-2941.
- Ellrod, G. P., Knapp, D. I. (1992). Weather and Forecasting 7, 150-165.
- Hamed, K. H., Rao, A. R. (1998). Journal of Hydrology 204, 182-196.
- Pettitt, A. N. (1979). Applied Statistics 28, 126-135.

## Cite

See `CITATION.cff`. A Zenodo DOI will be added with the first release.

## Licence

MIT (code). Data remain under their providers' licences.

---

## Resume (FR)

Les reanalyses meteo indiquent +55 % de turbulence en air clair severe au-dessus
de l'Atlantique Nord entre 1979 et 2020. Nous testons si une partie de cette
hausse vient de l'arrivee massive des mesures d'avions dans les modeles vers
1997, en comparant ERA5 et JRA-3Q (avec avions) a 20CRv3 (pression au sol
seulement). Nous retrouvons +48 % dans ERA5 (publie : +55 %) et +52 % dans
JRA-3Q. Sur 1980-2015, la reanalyse sans avions ne monte que de +15 % (non
significatif), mais aucune marche n'apparait en 1997 (0 configuration sur 96).
Il n'y a donc pas d'artefact brutal, mais la taille de la hausse depend
fortement de la reanalyse. Notre test de validite fixe a l'avance (E0) echoue
de peu (r = 0,54 < 0,60) : conclusion officielle non tranchee sur H1.
