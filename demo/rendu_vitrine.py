"""Rendu 'vitrine' de la demo : meme calcul que demo_turbulence_3d.py,
avec un fond de carte (terres) et une mise en scene sans axes."""
import importlib.util
import sys

import numpy as np
import plotly.graph_objects as go
from global_land_mask import globe

spec = importlib.util.spec_from_file_location("demo", "demo_turbulence_3d.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
# grille plus fine pour le rendu (meme physique, meme calcul)
demo.LON = np.arange(-80.0, 20.01, 0.5)
demo.LAT = np.arange(20.0, 75.01, 0.5)
demo.P = np.linspace(450.0, 140.0, 32)
demo.Z = demo.altitude_isa(demo.P)

u, v, T = demo.champs_synthetiques()
ti1, ri = demo.diagnostics(u, v, T)
z_mid = 0.5 * (demo.Z[1:] + demo.Z[:-1]) / 1000.0
LON, LAT = demo.LON, demo.LAT
zz, yy, xx = np.meshgrid(z_mid, LAT, LON, indexing="ij")
vit = np.hypot(u, v)
vit_mid = 0.5 * (vit[1:] + vit[:-1])
seuil = np.percentile(ti1, 98)

Z_SOL = 6.2  # altitude (km) a laquelle on pose la carte, pour compacter la vue

# fond de carte : terres en gris clair, ocean blanc
glon = np.arange(-80, 20.01, 0.25)
glat = np.arange(20, 75.01, 0.25)
GLON, GLAT = np.meshgrid(glon, glat)
from scipy.ndimage import gaussian_filter
terre = gaussian_filter(globe.is_land(GLAT, GLON).astype(float), 1.2)

fig = go.Figure()
# traits de cote (contour du masque terre/mer), au sol
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
cs = plt.contour(GLON, GLAT, terre, levels=[0.5])
for seg in cs.allsegs[0]:
    if len(seg) < 12:
        continue
    fig.add_trace(go.Scatter3d(x=seg[:, 0], y=seg[:, 1], z=np.full(len(seg), Z_SOL),
                               mode="lines", line=dict(color="#a8a8a8", width=2.5),
                               hoverinfo="skip"))
plt.close("all")
fig.add_trace(go.Isosurface(
    x=xx.ravel(), y=yy.ravel(), z=zz.ravel(), value=vit_mid.ravel(),
    isomin=42, isomax=vit_mid.max(), surface_count=3, opacity=0.13,
    colorscale=[[0, "#9aa3ad"], [1, "#4a5560"]], showscale=False,
    caps=dict(x_show=False, y_show=False, z_show=False)))
fig.add_trace(go.Isosurface(
    x=xx.ravel(), y=yy.ravel(), z=zz.ravel(), value=ti1.ravel(),
    isomin=seuil, isomax=ti1.max(), surface_count=3, opacity=0.62,
    colorscale=[[0, "#ffb199"], [0.5, "#f26b3a"], [1, "#c42a0c"]], showscale=False,
    caps=dict(x_show=False, y_show=False, z_show=False),
    lighting=dict(ambient=0.55, diffuse=0.8, specular=0.25, roughness=0.6)))

rl, rp = demo.route_grand_cercle(-73.8, 40.6, -0.5, 51.5)
fig.add_trace(go.Scatter3d(x=rl, y=rp, z=np.full_like(rl, 11.0), mode="lines",
                           line=dict(color="#111111", width=7)))
# projection de la route au sol, en pointilles
fig.add_trace(go.Scatter3d(x=rl, y=rp, z=np.full_like(rl, Z_SOL + 0.02), mode="lines",
                           line=dict(color="#8c8c8c", width=3, dash="dash")))
villes = {"New York": (-73.8, 40.6), "Londres": (-0.5, 51.5)}
fig.add_trace(go.Scatter3d(
    x=[c[0] for c in villes.values()], y=[c[1] for c in villes.values()],
    z=[Z_SOL + 0.05] * 2, mode="markers+text", text=list(villes),
    textposition="top center", textfont=dict(size=22, color="#111111", family="Archivo, Arial"),
    marker=dict(size=6, color="#111111")))

ax = dict(visible=False, showbackground=False)
fig.update_layout(
    showlegend=False, paper_bgcolor="white", margin=dict(l=0, r=0, t=0, b=0),
    scene=dict(xaxis=ax, yaxis=ax, zaxis=dict(ax, range=[Z_SOL, 13.5]),
               aspectmode="manual", aspectratio=dict(x=2.3, y=1.25, z=0.55),
               camera=dict(eye=dict(x=-1.0, y=-1.6, z=0.72),
                           center=dict(x=0.05, y=0.05, z=-0.12))),
    annotations=[dict(text="DEMO : jet stream synthetique, pas des donnees ERA5",
                      x=0.99, y=0.02, xref="paper", yref="paper", xanchor="right",
                      showarrow=False, font=dict(size=16, color="#8c8c8c", family="Archivo, Arial"))])
out = sys.argv[1] if len(sys.argv) > 1 else "rendu_vitrine.html"
fig.write_html(out, include_plotlyjs=True)
print("ok", out)
