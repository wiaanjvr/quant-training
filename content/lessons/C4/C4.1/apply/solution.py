import numpy as np
import pandas as pd
from scipy.optimize import brentq


def account_history(transactions, prices, account_id):
    """Daily closing value and external flow (deposits less withdrawals) of one account, in its own currency."""
    rows = transactions[transactions["account_id"] == account_id]
    closes = prices.pivot(index="date", columns="ticker", values="close")
    dates = closes.index[closes.index >= rows["date"].min()]
    cash = rows.groupby("date")["amount"].sum().reindex(dates, fill_value=0.0).cumsum()
    trades = rows[rows["type"].isin(["BUY", "SELL"])]
    signed = trades["quantity"].where(trades["type"] == "BUY", -trades["quantity"])
    positions = (trades.assign(signed=signed)
                 .pivot_table(index="date", columns="ticker", values="signed", aggfunc="sum")
                 .reindex(dates).fillna(0.0).cumsum())
    value = cash + (positions * closes.loc[dates, positions.columns]).sum(axis=1)
    external = rows[rows["type"].isin(["DEPOSIT", "WITHDRAWAL"])]
    flow = external.groupby("date")["amount"].sum().reindex(dates, fill_value=0.0)
    return pd.DataFrame({"value": value, "flow": flow.astype(float)})


def performance(history):
    """Growth in value, time-weighted return (cumulative and ACT/365) and money-weighted return (ACT/365)."""
    value, flow = history["value"], history["flow"]
    twr = float(((value - flow) / value.shift(1)).iloc[1:].prod() - 1)
    days = (history.index[-1] - history.index[0]).days
    years = (history.index - history.index[0]).days.to_numpy() / 365
    cash = -flow.to_numpy(dtype=float)
    cash[0] = -value.iloc[0]                   # the opening value is the first investment
    cash[-1] += value.iloc[-1]
    mwr = brentq(lambda m: np.sum(cash / (1 + m) ** years), -0.99, 10.0)
    return {
        "growth": float(value.iloc[-1] / value.iloc[0] - 1),
        "twr": twr,
        "twr_annual": float((1 + twr) ** (365 / days) - 1),
        "mwr": float(mwr),
    }


transactions = pd.read_csv("transactions.csv", parse_dates=["date"])
prices = pd.read_csv("prices.csv", parse_dates=["date"])
result = performance(account_history(transactions, prices, "ACC0009"))
print({name: round(value, 4) for name, value in result.items()})
