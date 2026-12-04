# Results to date

Section 0 is the real-data run (ERA5 and JRA-3Q final, 20CRv3 preliminary:
14 of 36 years). Sections 1-2 validate the method on data with a known answer.

## 0. Real data (`results/real_preliminary/`)

See README "Results on real data" for the tables and their reading. Figures:

![series](../results/real_preliminary/fig1_series.png)

Yearly frequency of the MOG and SOG proxies, relative to each dataset's
1980-2015 mean; dashed lines are Sen slopes.

![difference](../results/real_preliminary/fig2_difference_break.png)

E4: difference of standardized anomalies (aircraft-era reanalysis minus
20CRv3) on the 14 common years. Horizontal bars are the pre- and post-1997
means. No significant step.

![maps](../results/real_preliminary/fig3_maps.png)

Where the MOG proxy occurs (% of days above P99, 1980-2015): the three
reanalyses agree on the geography (spatial r = 0.65-0.70 with 20CRv3).

![sensitivity](../results/real_preliminary/fig4_sensitivity.png)

E5: 1997 step for 96 configurations; none is significant after
Benjamini-Hochberg control.

## 1. Statistical validation (Monte Carlo, `results/validation/`)

Setup: 36 years (1980-2015), break year 1997, shared AR(1) climate variability
(lag-1 correlation 0.3), dataset-specific noise 0.35 sd, 2000 simulations.

### V1 - false alarms of trend tests

| lag-1 autocorrelation | classical MK | Hamed-Rao | AR(1)-corrected |
|---|---|---|---|
| 0.0 | 5.1 % | 10.8 % | 4.3 % |
| 0.3 | 13.1 % | 17.2 % | 5.8 % |
| 0.5 | 22.5 % | 19.4 % | 6.3 % |

Lesson: with 36 annual values, ignoring autocorrelation doubles to quadruples
false alarms, and the popular Hamed-Rao correction does not fix it. Any trend
claim on such short series should state which correction was used.

### V2 - detection power for a 1997 step

![power](../results/validation/fig_validation_power.png)

| step (sd) | ERA5 alone | ERA5 minus 20CRv3 (regression) | Pettitt on difference |
|---|---|---|---|
| 0.0 | 7.5 % | 4.6 % | 1.5 % |
| 0.4 | 10.6 % | 21.1 % | 34.9 % |
| 0.8 | 17.5 % | 62.7 % | 93.5 % |
| 1.0 | 24.8 % | 80.6 % | 98.2 % |
| 1.6 | 45.9 % | 99.5 % | 100 % |

### V3 - trend inflation by an undetected step

| step (sd) | apparent trend / true trend |
|---|---|
| 0 | 1.00 |
| 0.25 | 1.24 |
| 0.5 | 1.50 |
| 1.0 | 2.01 |

## 2. Synthetic end-to-end test (`results/synthetic/`, `results/synthetic_null/`)

Three synthetic reanalyses observe one synthetic atmosphere (meandering jet,
seasonal cycle, interannual variability, +0.4 %/yr shear trend). They differ
in smoothing and noise; in the first run the two "with aircraft" datasets get
a sharper and slightly stronger upper jet from 1997.

![series](../results/synthetic/fig1_series.png)
![difference](../results/synthetic/fig2_difference_break.png)

| quantity | with artifact | negative control |
|---|---|---|
| E0 r (shear, ERA5 vs 20CRv3) | 0.97 | 0.99 |
| E3 SOG trend ratio ERA5 / 20CRv3 | 2.76 | 1.01 |
| E3 SOG trend ratio JRA-3Q / 20CRv3 | 4.17 | 1.18 |
| E4 step ERA5 minus 20CRv3 | +0.67 sd, p = 0.003 | +0.18 sd, p = 0.36 |
| E4 step JRA-3Q minus 20CRv3 | +0.50 sd, p = 0.03 | +0.02 sd, p = 0.92 |
| E4 Pettitt change year (ERA5 diff) | 1996 | 2007 (p = 0.68, not significant) |
| E5 significant positive steps (FDR) | 69 / 96 | 0 / 96 |

Note: absolute percentage changes in the synthetic runs (hundreds of %) are
not meaningful; the synthetic trend was chosen to be easy to see, and the
frequency of extremes reacts very non-linearly to shear.

## 3. Real data

Pending. Run `python -m catrobust experiments --out results/real` after the
downloads; `results/real/SUMMARY.md` will be produced automatically.
