# Results summary [PRELIMINARY: 20CRv3 14 of 36 years]

Sources: era5, jra3q, 20crv3, era5_on_jra3q_days

## E0 - Is 20CRv3 a valid control?

| pair | r shear (interannual) | r MOG (interannual) | r map |
|---|---|---|---|
| era5_vs_20crv3 | 0.08 | 0.77 | 0.65 |
| jra3q_vs_20crv3 | 0.02 | 0.00 | 0.70 |
| era5_on_jra3q_days_vs_20crv3 | -0.13 | 0.23 | 0.59 |

Control valid: **False** (20CRv3 is a usable control if detrended interannual shear correlation >= 0.6)

## E1 - ERA5 reproduction (1979-2020)

| class | change (%) | 90% CI | MK p (corrected) | published |
|---|---|---|---|---|
| MOG | 12.5 | [1.6, 25.2] | 0.119 | +37 |
| SOG | 48.0 | [20.3, 88.4] | 0.022 | +55 |

Order-of-magnitude check only: daily means on a 1.5 deg grid and one diagnostic, versus hourly 0.25 deg ERA5 and 21 diagnostics in the published study.

## E2 - ERA5, all available years

- MOG: 1979-2022, change 5.6 %, MK p = 0.454
- SOG: 1979-2022, change 34.9 %, MK p = 0.124

## E3 - Trends 1980-2015 (severe-or-greater proxy, TI1 P99.9)

| source | aircraft data | change (%) | 90% CI | MK p | ratio to 20CRv3 |
|---|---|---|---|---|---|
| era5 | True | 39.3 | [11.8, 76.8] | 0.087 | 0.68 |
| jra3q | True | 51.9 | [10.6, 111.7] | 0.093 | 0.89 |
| 20crv3 | False | 58.1 | [19.8, 123.1] | 0.443 | 1.00 |
| era5_on_jra3q_days | True | 54.9 | [19.7, 100.1] | 0.111 | 0.94 |

## E4 - Break test on the difference series

| difference | Pettitt year | Pettitt p | step 1997 (sd) | step p | step / own change |
|---|---|---|---|---|---|
| era5_minus_20crv3 | 1997 | 0.503 | 0.59 +/- 0.56 | 0.3102 | 0.56 |
| jra3q_minus_20crv3 | 1987 | 1.000 | 0.61 +/- 1.51 | 0.6939 | 0.56 |
| era5_on_jra3q_days_minus_20crv3 | 2010 | 1.000 | -0.57 +/- 1.58 | 0.7277 | -0.62 |

Aircraft-era artifact detected: **False**

## E5 - Sensitivity

0 of 96 configurations show a significant positive 1997 step after FDR control (0 %).
