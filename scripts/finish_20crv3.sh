#!/usr/bin/env bash
# Finish the 20CRv3 download, repair truncated slices, then rerun everything.
# Run from the repository root:  bash scripts/finish_20crv3.sh
# Needs: pip install -e ".[all]"  and the NOAA PSL server to be online.
set -euo pipefail
# years already present in data/processed are skipped
python -m catrobust download era5 --start 1979 --end 2022
python -m catrobust download jra3q --start 1980 --end 2015
python -m catrobust download 20crv3 --start 1980 --end 2015
python -m catrobust repair-20crv3 --start 1980 --end 2015
python -m catrobust process era5 jra3q 20crv3
python -m catrobust experiments --out results/real
