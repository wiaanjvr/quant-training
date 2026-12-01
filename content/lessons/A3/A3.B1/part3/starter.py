# The data desk audit, part 3: prove the returns and draw them.
# Write family_totals, money_weighted_return and chart_pack to Tobias's specification, and
# the tests that prove the key numbers.
#
# In your workspace: prices.csv, transactions.csv, accounts.csv, clients.csv and fx_rates.csv.

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize

# ---- Part 2: reference solution (what part 3 builds on) ------------------------------------------

def valuation(transactions, prices, accounts):
    """Daily value and external flows of each account, in its own currency.

    `prices` is a wide table of closes (business days by ticker). Returns (values, flows), each indexed
    like `prices` with one column per account in the order given.
    """
    accounts = list(accounts)
    dates = prices.index
    tx = transactions.assign(date=pd.to_datetime(transactions["date"]))
    tx = tx[tx["account_id"].isin(accounts)].sort_values("date")

    cash = tx.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum", fill_value=0.0)
    cash = cash.reindex(columns=accounts, fill_value=0.0).cumsum()
    cash = cash.reindex(dates, method="ffill").fillna(0.0)

    trades = tx[tx["type"].isin(["BUY", "SELL"])]
    invested = pd.DataFrame(0.0, index=dates, columns=accounts)
    if len(trades):
        signed = trades["quantity"].where(trades["type"] == "BUY", -trades["quantity"])
        held = (
            trades.assign(signed=signed)
            .pivot_table(index="date", columns=["account_id", "ticker"], values="signed", aggfunc="sum", fill_value=0.0)
            .cumsum()
            .reindex(dates, method="ffill")
            .fillna(0.0)
        )
        closes = prices[held.columns.get_level_values("ticker")].to_numpy()
        market = held * closes
        invested = market.T.groupby(level="account_id").sum().T.reindex(columns=accounts, fill_value=0.0)
    values = cash + invested

    moves = tx[tx["type"].isin(["DEPOSIT", "WITHDRAWAL"])]
    flows = moves.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum")
    flows = flows.reindex(index=dates, columns=accounts).fillna(0.0)
    return values, flows


def daily_returns(values, flows):
    """Daily time-weighted returns: each close's value net of that day's flows, over the previous close's
    value. A day after a close with no value is not measured (NaN)."""
    previous = values.shift(1)
    returns = (values - flows) / previous.where(previous != 0) - 1
    return returns.iloc[1:]


def monthly_returns(values, flows):
    """Monthly time-weighted returns: each calendar month's daily returns, compounded. A month with no
    measured day is NaN."""
    daily = daily_returns(values, flows)
    return (1 + daily).resample("ME").prod(min_count=1) - 1


# ---- Part 3: your work starts here ---------------------------------------------------------------


if __name__ == "__main__":
    prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    prices = prices.loc["2025-11-17":"2026-10-30"]  # the reporting period
    accounts = pd.read_csv("accounts.csv")
    values, flows = valuation(pd.read_csv("transactions.csv"), prices, accounts["account_id"].tolist())
    print(values.shape, "account values:", values.index[0].date(), "to", values.index[-1].date())
