import numpy as np
import pandas as pd
from scipy.optimize import brentq


def year_fractions(dates):
    """Years from the first date to each date (calendar days / 365), as a NumPy array of floats."""
    stamps = pd.to_datetime(list(dates))
    return ((stamps - stamps[0]).days / 365).to_numpy(dtype=float)


def npv(rate, times, amounts):
    """Net present value of `amounts` received at `times` (years) at an annual `rate`."""
    times = np.asarray(times, dtype=float)
    amounts = np.asarray(amounts, dtype=float)
    return float(np.sum(amounts / (1 + rate) ** times))


def money_weighted_return(dates, amounts, low=-0.99, high=10.0):
    """Annual rate at which the dated amounts have a net present value of zero.

    Amounts are from the family's point of view: money paid in is negative, money taken out
    (including the closing value) is positive. Raises ValueError if the NPV does not change
    sign between `low` and `high`.
    """
    times = year_fractions(dates)
    f = lambda rate: npv(rate, times, amounts)  # noqa: E731
    if f(low) * f(high) > 0:
        raise ValueError(f"no sign change in the NPV between {low} and {high}: no rate to find")
    return brentq(f, low, high)


def period_return(annual_rate, days):
    """Return over `days` calendar days at a constant `annual_rate` (365-day year)."""
    return (1 + annual_rate) ** (days / 365) - 1


def test_single_deposit():
    rate = money_weighted_return(["2025-01-01", "2025-07-01"], [-1_000_000, 1_050_000])
    assert abs(rate - (1.05 ** (365 / 181) - 1)) < 1e-9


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
