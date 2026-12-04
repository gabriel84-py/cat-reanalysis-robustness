# Results summary [SYNTHETIC DATA, NO ARTIFACT (negative control)]

Sources: era5, jra3q, 20crv3

## E0 - Is 20CRv3 a valid control?

| pair | r shear (interannual) | r MOG (interannual) | r map |
|---|---|---|---|
| era5_vs_20crv3 | 0.99 | 0.99 | 0.96 |
| jra3q_vs_20crv3 | 0.99 | 0.99 | 0.96 |

Control valid: **True** (20CRv3 is a usable control if detrended interannual shear correlation >= 0.6)

## E1 - ERA5 reproduction (1979-2020)

| class | change (%) | 90% CI | MK p (corrected) | published |
|---|---|---|---|---|
| MOG | 81.7 | [38.8, 168.2] | 0.003 | +37 |
| SOG | 122.9 | [70.2, 221.9] | 0.001 | +55 |

Order-of-magnitude check only: daily means on a 1.5 deg grid and one diagnostic, versus hourly 0.25 deg ERA5 and 21 diagnostics in the published study.

## E2 - ERA5, all available years

- MOG: 1980-2022, change 98.3 %, MK p = 0.001
- SOG: 1980-2022, change 147.4 %, MK p = 0.000

## E3 - Trends 1980-2015 (severe-or-greater proxy, TI1 P99.9)

| source | aircraft data | change (%) | 90% CI | MK p | ratio to 20CRv3 |
|---|---|---|---|---|---|
| era5 | True | 96.1 | [47.3, 155.5] | 0.005 | 1.01 |
| jra3q | True | 112.5 | [49.2, 207.7] | 0.005 | 1.18 |
| 20crv3 | False | 95.0 | [44.1, 152.8] | 0.002 | 1.00 |

## E4 - Break test on the difference series

| difference | Pettitt year | Pettitt p | step 1997 (sd) | step p |
|---|---|---|---|---|
| era5_minus_20crv3 | 2007 | 0.678 | 0.18 +/- 0.20 | 0.3594 |
| jra3q_minus_20crv3 | 2003 | 0.880 | 0.02 +/- 0.19 | 0.9246 |

Aircraft-era artifact detected: **False**

## E5 - Sensitivity

0 of 96 configurations show a significant positive 1997 step after FDR control (0 %).
