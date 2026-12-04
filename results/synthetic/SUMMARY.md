# Results summary [SYNTHETIC DATA with a known 1997 artifact]

Sources: era5, jra3q, 20crv3

## E0 - Is 20CRv3 a valid control?

| pair | r shear (interannual) | r MOG (interannual) | r map |
|---|---|---|---|
| era5_vs_20crv3 | 0.97 | 0.94 | 0.96 |
| jra3q_vs_20crv3 | 0.97 | 0.94 | 0.96 |

Control valid: **True** (20CRv3 is a usable control if detrended interannual shear correlation >= 0.6)

## E1 - ERA5 reproduction (1979-2020)

| class | change (%) | 90% CI | MK p (corrected) | published |
|---|---|---|---|---|
| MOG | 233.2 | [113.3, 507.8] | 0.000 | +37 |
| SOG | 392.9 | [164.1, 1327.3] | 0.000 | +55 |

Order-of-magnitude check only: daily means on a 1.5 deg grid and one diagnostic, versus hourly 0.25 deg ERA5 and 21 diagnostics in the published study.

## E2 - ERA5, all available years

- MOG: 1980-2022, change 258.6 %, MK p = 0.000
- SOG: 1980-2022, change 518.9 %, MK p = 0.000

## E3 - Trends 1980-2015 (severe-or-greater proxy, TI1 P99.9)

| source | aircraft data | change (%) | 90% CI | MK p | ratio to 20CRv3 |
|---|---|---|---|---|---|
| era5 | True | 262.6 | [90.5, 656.5] | 0.002 | 2.76 |
| jra3q | True | 396.7 | [133.1, 1224.0] | 0.001 | 4.17 |
| 20crv3 | False | 95.0 | [44.1, 152.8] | 0.002 | 1.00 |

## E4 - Break test on the difference series

| difference | Pettitt year | Pettitt p | step 1997 (sd) | step p |
|---|---|---|---|---|
| era5_minus_20crv3 | 1996 | 0.018 | 0.67 +/- 0.21 | 0.0027 |
| jra3q_minus_20crv3 | 1996 | 0.010 | 0.50 +/- 0.22 | 0.0319 |

Aircraft-era artifact detected: **True**

## E5 - Sensitivity

69 of 96 configurations show a significant positive 1997 step after FDR control (72 %).
