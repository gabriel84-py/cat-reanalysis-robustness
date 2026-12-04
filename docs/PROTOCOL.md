# Protocol (fixed before looking at real data)

This file records every analysis choice **before** the real reanalyses are
downloaded, so that results cannot steer the method (pre-registration in the
spirit of open science). Any later change must be listed at the bottom with a
date and a reason.

## Hypotheses

- H0 (climate signal): the 1980-2015 trend in North Atlantic CAT frequency is
  the same, within uncertainty, in reanalyses with and without aircraft data,
  and the difference series shows no step in 1997.
- H1 (partial artifact): ERA5 and/or JRA-3Q show a larger trend than 20CRv3,
  and their difference with 20CRv3 shows a positive step around 1997.

## Data

| dataset | observations | grid used | period | access |
|---|---|---|---|---|
| ERA5 | all, incl. aircraft | 1.5 deg, 6-hourly -> daily mean | 1979-2025 (CDS) or 1979-2022 (WB2) | CDS API / WeatherBench2 |
| JRA-3Q | all, incl. aircraft | 1.25 deg -> 1.5 deg, daily mean | 1980-2022 | NSF NCAR GDEX d640000 |
| 20CRv3 | surface pressure only | 1 deg ensemble-mean daily -> 1.5 deg | 1980-2015 | NOAA PSL OPeNDAP |

Levels 200, 250, 300 hPa. Domain 24-76N, 91W-21E. Common grid 1.5 deg.

## Diagnostics (250 hPa, layer 200-300 hPa)

VWS (vertical wind shear), DEF (horizontal deformation with spherical metric
terms), TI1 = VWS x DEF (Ellrod and Knapp 1992), RIINV = 1/Ri.

## Turbulence classes

Each dataset gets its own thresholds from its own 1980-2015 distribution of
point-days in the North Atlantic box (40-70N, 70W-10W):
MOG proxy = P99, SOG proxy = P99.9. Annual metric = % of point-days above.

## Primary outcome (decided in advance)

E4, TI1 SOG proxy, North Atlantic box, all seasons: step at 1997 in
(ERA5 minus 20CRv3) standardized anomalies, trend+step regression with
AR(1)-adjusted degrees of freedom. Significance level 0.05. Pettitt test as
a secondary check. E0 must pass (r >= 0.6) for E4 to be interpreted.

## Secondary outcomes

E1, E2, E3 as in README. E5: 3 diagnostics x 4 thresholds x 4 regions x
2 seasons = 96 configurations, Benjamini-Hochberg FDR at q = 0.05.

## Decision rules

- E0 fails -> report that 20CRv3 cannot serve as a control at this resolution;
  no conclusion on H1.
- E0 passes, primary E4 step significant and positive, and the same sign in
  JRA-3Q minus 20CRv3 -> evidence for H1; report the share of the ERA5 trend
  that the step explains.
- Otherwise -> no evidence for an aircraft-era artifact (support for H0 at the
  detectable size given by validation V2, about 0.8-1.0 sd).

## Changes log

- 2026-12-04: Mann-Kendall correction switched from Hamed-Rao to the
  bias-corrected AR(1) factor, because validation V1 showed Hamed-Rao gives
  about 11 % false alarms on 36-year white noise. Decided on synthetic data only.
