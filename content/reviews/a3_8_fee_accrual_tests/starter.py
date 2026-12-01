import numpy as np
import pandas as pd


# The firm's function. Leave it as it is; write its tests below.
def daily_fees(values, annual_bps):
    """The management fee accrued on each day, from that day's portfolio value.

    values      Series of end-of-day portfolio values, indexed by date, in the account's currency
    annual_bps  the annual fee rate in basis points (100 bp is 1% a year)

    Each day's fee is that day's value x annual_bps / 10,000 / 365. A day with no value (NaN) has no fee
    (NaN), so that the gap is visible on the statement. Returns a Series with the same index.
    """
    return values * annual_bps / 10_000 / 365


# Your tests: plain functions whose names start with test_ and which take no arguments.
