#!/usr/bin/env bash
# Full real-data run on a machine with normal internet access.
# Usage: bash scripts/run_real.sh [cds|wb2]
set -euo pipefail
BACKEND="${1:-wb2}"
END_ERA5=2022
if [ "$BACKEND" = "cds" ]; then END_ERA5=2025; fi
python -m catrobust download 20crv3 --start 1980 --end 2015
python -m catrobust repair-20crv3 --start 1980 --end 2015
python -m catrobust download era5 --start 1979 --end "$END_ERA5" --backend "$BACKEND"
python -m catrobust download jra3q --start 1980 --end 2015
python -m catrobust process era5 jra3q 20crv3
python -m catrobust experiments --out results/real
