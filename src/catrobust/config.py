"""Central configuration: grids, regions, periods, thresholds.

Every experiment reads its parameters from here so that a run is fully
described by this file plus the command line.
"""
from dataclasses import dataclass, field

import numpy as np

# Pressure levels used by every diagnostic (hPa). 250 hPa is the cruise level;
# 200 and 300 hPa bound the layer used for vertical derivatives.
LEVELS = (200, 250, 300)
UPPER, MID, LOWER = LEVELS

# Download domain (wider than the analysis box, so sub-boxes can be tested).
DOMAIN = dict(lat_min=24.0, lat_max=76.0, lon_min=-91.0, lon_max=21.0)

# Common analysis grid shared by all reanalyses (1.5 deg, the coarsest
# grid we can afford for 20CRv3-to-ERA5 comparisons without extrapolation).
GRID_STEP = 1.5
COMMON_LAT = np.round(np.arange(25.5, 75.0, GRID_STEP), 2)
COMMON_LON = np.round(np.arange(-88.5, 20.0, GRID_STEP), 2)


@dataclass(frozen=True)
class Box:
    name: str
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float

    def contains(self, lat, lon):
        return ((lat >= self.lat_min) & (lat <= self.lat_max)
                & (lon >= self.lon_min) & (lon <= self.lon_max))


# Main analysis box: the North Atlantic flight corridor.
NORTH_ATLANTIC = Box("north_atlantic", 40.0, 70.0, -70.0, -10.0)
# Sub-boxes for the sensitivity experiment (E5).
NA_WEST = Box("na_west", 40.0, 70.0, -70.0, -40.0)
NA_EAST = Box("na_east", 40.0, 70.0, -40.0, -10.0)
EUROPE = Box("europe", 40.0, 60.0, -10.0, 20.0)

# Periods.
BASELINE = (1980, 2015)          # threshold climatology, common to all 3 datasets
COMMON_PERIOD = (1980, 2015)     # 20CRv3 ends in 2015
REPRO_PERIOD = (1979, 2020)      # period of Prosser et al. (2023)
BREAK_YEAR = 1997                # suspected start of the aircraft-data era

# Percentile thresholds. "MOG" and "SOG" are proxies for moderate-or-greater
# and severe-or-greater turbulence; they are percentiles of each dataset's own
# distribution, so datasets with different resolutions stay comparable.
PCT_MOG = 99.0
PCT_SOG = 99.9
SENSITIVITY_PCTS = (98.0, 99.0, 99.5, 99.9)

SOURCES = ("era5", "jra3q", "20crv3")
WITH_AIRCRAFT = {"era5": True, "jra3q": True, "20crv3": False,
                 "era5_on_jra3q_days": True}


@dataclass
class RunConfig:
    sources: tuple = SOURCES
    box: Box = NORTH_ATLANTIC
    baseline: tuple = BASELINE
    common_period: tuple = COMMON_PERIOD
    break_year: int = BREAK_YEAR
    diagnostics: tuple = ("TI1", "VWS", "RIINV")
    extra: dict = field(default_factory=dict)
