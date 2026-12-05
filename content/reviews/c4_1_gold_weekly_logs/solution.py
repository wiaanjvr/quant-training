import numpy as np
import pandas as pd


def weekly_log_returns(nav):
    """Sum of daily log returns in each week ending on a Friday, indexed by the Friday."""
    daily = np.log(nav).diff().dropna()
    weeks = daily.resample("W-FRI")
    return weeks.sum()[weeks.count() > 0]


def annual_compound(nav):
    """Annualised compound return of the whole series, with the firm's 252 days a year."""
    return float((nav.iloc[-1] / nav.iloc[0]) ** (252 / (len(nav) - 1)) - 1)


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
kgld = funds[funds["fund_id"] == "KGLD"].set_index("date")["nav"]
print(weekly_log_returns(kgld).tail(3))
print(round(annual_compound(kgld), 4))
