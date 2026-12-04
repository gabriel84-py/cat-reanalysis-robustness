# Is the rise in clear-air turbulence real, or partly an artifact of aircraft data?

**A three-reanalysis robustness test of North Atlantic clear-air turbulence (CAT) trends.**

Gabriel Jean Vermeille and Timothe Jaga--Bouhamouche
Lycee Jean-Vilar, Villeneuve-les-Avignon, France

> **Status (December 2026):** the full pipeline is written, tested (14 unit
> tests) and validated on synthetic data with a known answer (positive and
> negative controls). **The run on the real reanalyses has not been done yet**:
> it needs internet access to the data servers (see "Run on real data").
> No result in this repository is a measurement of the real atmosphere.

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

## Results so far (methods only, no real data yet)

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
python -m pytest                       # 14 tests, a few seconds
python -m catrobust validate           # Monte Carlo, ~10 s
python -m catrobust synthetic --clean  # full pipeline on known-truth data, ~2 min
```

## Run on real data

You need a normal internet connection (a laptop at home, or Google Colab:
`notebooks/run_on_colab.ipynb`).

1. **ERA5** - either create a free account on the
   [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), accept
   the ERA5 licence and put your key in `~/.cdsapirc`, then
   `python -m catrobust download era5 --start 1979 --end 2025 --backend cds`;
   or, with no account, use the WeatherBench2 copy (1959 to January 2023):
   `--backend wb2`.
2. **20CRv3** (no account): `python -m catrobust download 20crv3 --start 1980 --end 2015`
3. **JRA-3Q** (NSF NCAR GDEX): `python -m catrobust jra3q-catalog` to check the
   variable names, then `python -m catrobust download jra3q --start 1980 --end 2022`
4. `python -m catrobust process era5 jra3q 20crv3`
5. `python -m catrobust experiments --out results/real`

Expected volume: about 7 GB for ERA5 on the 1.5 deg grid, less for the others;
processed diagnostics take a few hundred MB.

## Limitations (known before seeing real data)

- Daily means on a 1.5 deg grid smooth the jet; absolute values are lower than
  in hourly 0.25 deg ERA5. Percentile thresholds make datasets comparable, but
  E1 is only an order-of-magnitude comparison with the published +55 %.
- The 20CRv3 daily files are ensemble means (smoother than one member). E0
  checks whether it still tracks ERA5; if it does not, the control is invalid
  and we say so.
- One region (North Atlantic) and four diagnostics; published studies use up
  to 21 diagnostics.
- JRA-3Q catalog names must be checked on first use (see above).
- The three download functions follow the providers' documentation but could
  not be run from our development environment (no access to the data servers).
  Expect small fixes on the first real run; the processing, statistics and
  experiments are fully tested.

## Repository layout

```
src/catrobust/   diagnostics.py  stats.py  pipeline.py  experiments.py
                 validation.py   figures.py  cli.py  config.py
                 data/ era5.py jra3q.py cr20v3.py synthetic.py common.py
tests/           unit tests (diagnostics, statistics, pipeline)
results/         validation/, synthetic/, synthetic_null/  (figures + JSON)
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
seulement). Le code est complet et valide sur des donnees synthetiques : il
detecte un artefact cache quand il existe et n'en invente pas quand il n'y en a
pas. Le calcul sur les vraies donnees reste a faire.
