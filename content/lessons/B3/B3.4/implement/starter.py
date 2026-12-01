import math

import numpy as np
import pandas as pd
from scipy import stats

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().iloc[1:]
THRESHOLD = returns.loc["2024-03-12"]     # the loss of 12 March 2024


def normal_tail(returns, threshold):
    """P(X <= threshold) under a normal with the sample mean and standard deviation (ddof=1) of returns."""
    ...


def t_tail(returns, threshold):
    """P(X <= threshold) under a Student t fitted to returns with scipy.stats.t.fit."""
    ...


def empirical_tail(returns, threshold):
    """Share of returns at or below threshold."""
    ...


def return_period_years(p):
    """Once in how many years a day with daily probability p occurs, with 252 trading days a year."""
    ...
