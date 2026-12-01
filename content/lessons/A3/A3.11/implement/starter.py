import numpy as np
import pandas as pd
from scipy.optimize import brentq


def year_fractions(dates):
    """Years from the first date to each date (calendar days / 365), as a NumPy array of floats."""
    # Replace the line below.
    return np.zeros(len(dates))


def npv(rate, times, amounts):
    """Net present value of `amounts` received at `times` (years) at an annual `rate`."""
    return 0.0


def money_weighted_return(dates, amounts, low=-0.99, high=10.0):
    """Annual rate at which the dated amounts have a net present value of zero.

    Amounts are from the family's point of view: money paid in is negative, money taken out
    (including the closing value) is positive. Raises ValueError if the NPV does not change
    sign between `low` and `high`.
    """
    return 0.0


def period_return(annual_rate, days):
    """Return over `days` calendar days at a constant `annual_rate` (365-day year)."""
    return 0.0


def test_single_deposit():
    # Pay in 1,000,000 on 2025-01-01; worth 1,050,000 on 2025-07-01 (181 days later).
    ...


# Scratch area: the Iyer Family Trust's year (ACC0033, pounds).
transactions = pd.read_csv("transactions.csv", parse_dates=["date"])
iyer = transactions[
    (transactions["account_id"] == "ACC0033")
    & transactions["type"].isin(["DEPOSIT", "WITHDRAWAL"])
    & (transactions["date"] >= "2026-01-01")
]
dates = ["2025-12-31", *iyer["date"], "2026-10-30"]
amounts = [-1_662_995.89, *(-iyer["amount"]), 2_263_627.94]   # the family's point of view

annual = money_weighted_return(dates, amounts)
print(f"{len(iyer)} flows this year")
print(f"Money-weighted return: {annual:.2%} a year")
print(f"Over the 303 days: {period_return(annual, 303):.2%}")
