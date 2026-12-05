#!/bin/sh
# Rebuild every file the C4.7 to C4.B1 lessons ship (run from this folder with the sandbox Python), then copy them:
#   out/corvid_nav.csv                  -> C4.7/files, C4.7/master/files
#   out/usd_bills_monthly.csv           -> C4.P2/part1/files
#   out/factors_monthly.csv             -> C4.8/files, C4.8/master/files, C4.9/files, C4.9/apply/files, C4.9/master/files, C4.P2/part*/files
#   out/panel.parquet                   -> C4.8/files
#   out/wrenfield_*.csv                 -> C4.8/master/files, C4.P2/part2/files, C4.P2/part3/files
#   out/strategies_returns.csv          -> C4.9/master/files, C4.P2/part2/files, C4.P2/part3/files
#   out/model_portfolios_daily.csv, out/asset_factors_daily.csv -> C4.P2/part2-3/files, C4.B1/part*/files
#   screening.py, pit.py                -> the C4.8, C4.9 and C4.P2 challenge files (pit.py there is cut to what each stage has taught)
set -e
PY=${PY:-../../../../../backend/sandbox/.venv/bin/python}
mkdir -p out
$PY gen_corvid.py out
$PY gen_bills.py out
$PY gen_factors.py out
$PY gen_wrenfield.py out
$PY gen_panel.py out
$PY gen_strategies.py out
$PY gen_daily.py out
