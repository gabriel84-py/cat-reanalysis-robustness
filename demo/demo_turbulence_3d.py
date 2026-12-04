"""Demo : diagnostics de turbulence en air clair sur un jet stream SYNTHETIQUE.

But : montrer a quoi ressemble la chaine de calcul du projet (cisaillement
vertical, deformation, indice d'Ellrod TI1, nombre de Richardson) et la carte
3D qu'elle produit. Les champs de vent et de temperature sont analytiques
(un jet de 60 m/s qui ondule au-dessus de l'Atlantique Nord), PAS des donnees
ERA5. Remplacer `champs_synthetiques()` par la lecture d'ERA5 donne le vrai
calcul, sans toucher au reste.

Usage : python3 demo_turbulence_3d.py  ->  carte_turbulence_3d.html
"""
import numpy as np
import plotly.graph_objects as go

R_TERRE = 6.371e6   # m
G = 9.81            # m s-2
KAPPA = 0.2857      # R/cp air sec

# ------------------------------------------------------------------ grille
LON = np.arange(-80.0, 20.01, 1.0)          # degres
LAT = np.arange(20.0, 75.01, 1.0)
P = np.array([400, 350, 300, 275, 250, 225, 200, 175, 150], float)  # hPa


def altitude_isa(p_hpa):
    """Altitude (m) d'un niveau de pression, atmosphere standard (troposphere)."""
    return 44330.0 * (1.0 - (p_hpa / 1013.25) ** 0.1903)


Z = altitude_isa(P)                         # (niveaux,)


def champs_synthetiques():
    """Vent (u, v) et temperature T sur la grille (niveau, lat, lon)."""
    lat3 = LAT[None, :, None]
    lon3 = LON[None, None, :]
    z3 = Z[:, None, None]

    # axe du jet qui ondule (onde de Rossby, longueur d'onde 50 degres)
    phi_jet = 47.0 + 9.0 * np.sin(2 * np.pi * (lon3 + 80.0) / 50.0)
    dphi_dlon = 9.0 * 2 * np.pi / 50.0 * np.cos(2 * np.pi * (lon3 + 80.0) / 50.0)

    # vitesse le long de l'axe : gaussienne en latitude et en altitude
    vitesse = (62.0 * np.exp(-((lat3 - phi_jet) / 5.5) ** 2)
               * np.exp(-((z3 - 10500.0) / 2800.0) ** 2))
    theta = np.arctan(dphi_dlon / np.cos(np.deg2rad(lat3)))
    u = vitesse * np.cos(theta)
    v = vitesse * np.sin(theta)

    # temperature : gradient vertical standard jusqu'a une tropopause qui
    # descend vers le pole, puis isotherme
    z_trop = 16000.0 - 7000.0 * (lat3 - 20.0) / 55.0
    t_surface = 300.0 - 0.6 * (lat3 - 20.0)
    T = np.where(z3 < z_trop, t_surface - 0.0065 * z3,
                 t_surface - 0.0065 * z_trop + 0.001 * (z3 - z_trop))
    return u, v, T


def diagnostics(u, v, T):
    """Cisaillement vertical, deformation, Ellrod TI1 et Richardson,
    calcules entre niveaux adjacents (niveaux intermediaires)."""
    dz = np.diff(Z)[:, None, None]
    du, dv = np.diff(u, axis=0), np.diff(v, axis=0)
    vws = np.sqrt(du ** 2 + dv ** 2) / dz                     # s-1

    # derivees horizontales (differences centrees), puis moyenne entre niveaux
    coslat = np.cos(np.deg2rad(LAT))[None, :, None]
    dx = R_TERRE * coslat * np.deg2rad(LON[1] - LON[0])
    dy = R_TERRE * np.deg2rad(LAT[1] - LAT[0])
    dudx = np.gradient(u, axis=2) / dx
    dvdx = np.gradient(v, axis=2) / dx
    dudy = np.gradient(u, axis=1) / dy
    dvdy = np.gradient(v, axis=1) / dy
    deform = np.sqrt((dudx - dvdy) ** 2 + (dvdx + dudy) ** 2)
    deform = 0.5 * (deform[1:] + deform[:-1])

    ti1 = vws * deform * 1e7                                  # 1e-7 s-2

    theta_pot = T * (1000.0 / P[:, None, None]) ** KAPPA
    n2 = G / (0.5 * (theta_pot[1:] + theta_pot[:-1])) * np.diff(theta_pot, axis=0) / dz
    ri = n2 / np.maximum(vws ** 2, 1e-10)
    return ti1, ri


def route_grand_cercle(lon1, lat1, lon2, lat2, n=120):
    """Points d'une route orthodromique (lon, lat) en degres."""
    l1, p1, l2, p2 = map(np.deg2rad, (lon1, lat1, lon2, lat2))
    d = np.arccos(np.sin(p1) * np.sin(p2) + np.cos(p1) * np.cos(p2) * np.cos(l2 - l1))
    f = np.linspace(0, 1, n)
    a = np.sin((1 - f) * d) / np.sin(d)
    b = np.sin(f * d) / np.sin(d)
    x = a * np.cos(p1) * np.cos(l1) + b * np.cos(p2) * np.cos(l2)
    y = a * np.cos(p1) * np.sin(l1) + b * np.cos(p2) * np.sin(l2)
    zz = a * np.sin(p1) + b * np.sin(p2)
    return np.rad2deg(np.arctan2(y, x)), np.rad2deg(np.arctan2(zz, np.hypot(x, y)))


def main():
    u, v, T = champs_synthetiques()
    ti1, ri = diagnostics(u, v, T)
    z_mid_km = 0.5 * (Z[1:] + Z[:-1]) / 1000.0

    # seuil "turbulence moderee ou plus" : 98e percentile de TI1, comme dans
    # le projet (seuil en percentile, pas en valeur absolue)
    seuil = np.percentile(ti1, 98)
    frac = (ti1 > seuil).mean() * 100
    print(f"TI1 max = {ti1.max():.2f} e-7 s-2 | seuil P98 = {seuil:.2f} | "
          f"Ri min = {ri.min():.2f} | volume au-dessus du seuil = {frac:.1f} %")

    zz, yy, xx = np.meshgrid(z_mid_km, LAT, LON, indexing="ij")
    vitesse = np.hypot(u, v)
    vit_mid = 0.5 * (vitesse[1:] + vitesse[:-1])

    fig = go.Figure()
    # coeur du jet stream (vent > 45 m/s), gris translucide
    fig.add_trace(go.Isosurface(
        x=xx.ravel(), y=yy.ravel(), z=zz.ravel(), value=vit_mid.ravel(),
        isomin=45, isomax=vit_mid.max(), surface_count=2, opacity=0.12,
        colorscale=[[0, "#8c8c8c"], [1, "#5e5e5e"]], showscale=False,
        caps=dict(x_show=False, y_show=False, z_show=False),
        name="Jet stream > 45 m/s"))
    # zones de turbulence diagnostiquee, rouge
    fig.add_trace(go.Isosurface(
        x=xx.ravel(), y=yy.ravel(), z=zz.ravel(), value=ti1.ravel(),
        isomin=seuil, isomax=ti1.max(), surface_count=3, opacity=0.55,
        colorscale=[[0, "#f5a38f"], [1, "#e8401c"]],
        colorbar=dict(title="Ellrod TI1<br>(1e-7 s-2)", len=0.6),
        caps=dict(x_show=False, y_show=False, z_show=False),
        name="Turbulence (TI1 > P98)"))

    # route New York -> Londres a 11 km
    rl, rp = route_grand_cercle(-73.8, 40.6, -0.5, 51.5)
    fig.add_trace(go.Scatter3d(x=rl, y=rp, z=np.full_like(rl, 11.0), mode="lines",
                               line=dict(color="#111111", width=6),
                               name="Vol New York - Londres (11 km)"))
    villes = {"New York": (-73.8, 40.6), "Londres": (-0.5, 51.5),
              "Paris": (2.35, 48.85), "Reykjavik": (-21.9, 64.1)}
    fig.add_trace(go.Scatter3d(
        x=[c[0] for c in villes.values()], y=[c[1] for c in villes.values()],
        z=[z_mid_km.min()] * len(villes), mode="markers+text",
        text=list(villes), textposition="top center",
        marker=dict(size=4, color="#111111"), name="Villes", showlegend=False))

    fig.update_layout(
        title=dict(text="Turbulence en air clair autour du jet stream<br>"
                        "<sup>DONNEES SYNTHETIQUES (jet analytique) - demo de la "
                        "chaine de calcul, pas un resultat ERA5</sup>",
                   font=dict(family="Archivo, Arial", size=20)),
        paper_bgcolor="white", font=dict(family="Archivo, Arial", color="#111111"),
        scene=dict(xaxis_title="Longitude", yaxis_title="Latitude",
                   zaxis_title="Altitude (km)",
                   aspectmode="manual", aspectratio=dict(x=2.2, y=1.2, z=0.6),
                   camera=dict(eye=dict(x=-1.4, y=-1.9, z=1.1))),
        legend=dict(x=0.01, y=0.95), margin=dict(l=0, r=0, t=70, b=0))
    fig.write_html("carte_turbulence_3d.html", include_plotlyjs=True)
    print("Carte ecrite : carte_turbulence_3d.html")


if __name__ == "__main__":
    main()
