#!/bin/sh
# Rebuild every file C8.1 to C8.4 ship (run from this folder with the sandbox Python), then copy them:
#   ../../build_founders.py            -> v1/research/founders.csv and its manifest entry (run it first, from the repository root)
#   out/broker_trials.csv              -> C8.1/master/files
#   out/research_panel.parquet         -> content/datasets/lessons/C8/ (declared as a dataset by C8.2 and C8.3.master)
#   out/dev_dataset.parquet            -> C8.2/master/files
#   out/founder_panel.parquet          -> content/datasets/lessons/C8/ (declared by C8.3, its Implement and Apply)
#   out/quarterly_income.parquet       -> C8.3/master/files
#   out/signal_panel.parquet           -> content/datasets/lessons/C8/ (declared by C8.4 and its challenges)
#   pit.py, signals.py, evaluation.py  -> the reviewed functions of earlier stages, in later stages' files
# c8ref.py is the independent reference for the prose figures; c8*_figures.py, c84_keys.py and c81_master_keys.py print
# every figure the lessons quote. C8.5's generators are in c85/.
set -e
PY=${PY:-../../../../../backend/sandbox/.venv/bin/python}
mkdir -p out
$PY gen_panels.py
$PY c81_figures.py out/broker_trials.csv
$PY gen_c82_master.py
$PY gen_c83_master.py
$PY gen_c84.py
