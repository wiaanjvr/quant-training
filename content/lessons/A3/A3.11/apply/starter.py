import numpy as np
import pandas as pd
from scipy import stats
from scipy.interpolate import interp1d


def daily_returns(valuations):
    """The portfolio's return each day after the first, with the family's flows removed, indexed by date."""
    ...


def time_weighted_return(valuations):
    """Annualised time-weighted return over the whole history (365-day year)."""
    ...


def return_profile(returns, threshold=-0.03):
    """Summary statistics and three estimates of the chance of a day at or below `threshold`."""
    ...


def deposit_rate(tenors, rates, months):
    """Deposit rate for `months`, interpolated linearly between quotes; ValueError outside them."""
    ...


# Scratch area: Camille's three questions.
valuations = pd.read_csv("iyer_valuations.csv", parse_dates=["date"])
print(valuations.head())
