# Why the trend fit fails: fit_hessian, stable_rate, condition_number, fit_growth, then RAW_CONDITION,
# CENTRED_CONDITION and GROWTH, to Tobias's specification.
import numpy as np
import pandas as pd

from growth_fit import fit_trend

TICKERS = ["BWS", "TMH", "ALD", "HLD", "SBT", "ABE"]
