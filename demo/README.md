# Demo: 3D view of the diagnostics on an idealised jet

`demo_turbulence_3d.py` builds an ANALYTIC meandering jet (not reanalysis data),
computes vertical shear, deformation, Ellrod TI1 and the Richardson number, and
writes an interactive 3D map (plotly). `rendu_vitrine.py` makes a poster-style
version (needs `plotly` and `global-land-mask`; export a PNG from the HTML).

Run from this folder: `python demo_turbulence_3d.py` then `python rendu_vitrine.py`.
These pictures illustrate the method; they are not results.
