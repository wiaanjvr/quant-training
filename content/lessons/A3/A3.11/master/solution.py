import numpy as np
import pandas as pd
from scipy.optimize import brentq

LOW, HIGH = -0.9999, 1_000_000.0
FLOW_TYPES = ["DEPOSIT", "WITHDRAWAL"]


def _account_rows(transactions, holdings, account_id):
    """The account's transactions (dates converted, on a copy) and its holdings."""
    rows = transactions[transactions["account_id"] == account_id].copy()
    rows["date"] = pd.to_datetime(rows["date"])
    held = holdings[holdings["account_id"] == account_id]
    return rows, held


def closing_value(transactions, holdings, account_id):
    """Cash (the sum of every amount) plus the market value of the holdings."""
    rows, held = _account_rows(transactions, holdings, account_id)
    return float(rows["amount"].sum() + held["market_value"].sum())


def account_mwr(transactions, holdings, account_id, valuation_date):
    """Annualised money-weighted return of one account from its first external flow to valuation_date.

    Raises ValueError if the account has no deposits or withdrawals, or if no rate between
    -99.99% and +1,000,000% a year balances its flows.
    """
    rows, _ = _account_rows(transactions, holdings, account_id)
    flows = rows[rows["type"].isin(FLOW_TYPES)]
    if flows.empty:
        raise ValueError(f"{account_id} has no deposits or withdrawals")
    dates = pd.DatetimeIndex([*flows["date"], pd.Timestamp(valuation_date)])
    amounts = np.array([*(-flows["amount"]), closing_value(transactions, holdings, account_id)], dtype=float)
    times = ((dates - dates[0]).days / 365).to_numpy(dtype=float)
    npv = lambda rate: float(np.sum(amounts / (1 + rate) ** times))  # noqa: E731
    if npv(LOW) * npv(HIGH) > 0:
        raise ValueError(f"no rate balances the flows of {account_id}: check the ledger's signs")
    return brentq(npv, LOW, HIGH)


def mwr_table(transactions, holdings, valuation_date):
    """One row per account with an external flow: first_flow, days, flows, closing_value, mwr, reported."""
    end = pd.Timestamp(valuation_date)
    flows = transactions[transactions["type"].isin(FLOW_TYPES)].copy()
    flows["date"] = pd.to_datetime(flows["date"])
    rows = []
    for account_id, group in flows.groupby("account_id"):
        try:
            rate = account_mwr(transactions, holdings, account_id, valuation_date)
        except ValueError:
            rate = float("nan")
        first = group["date"].min()
        rows.append({
            "account_id": account_id,
            "first_flow": first,
            "days": (end - first).days,
            "flows": len(group),
            "closing_value": closing_value(transactions, holdings, account_id),
            "mwr": rate,
        })
    table = pd.DataFrame(rows).set_index("account_id").sort_index()
    held_long = table["days"] >= 365
    table["reported"] = table["mwr"].where(held_long, (1 + table["mwr"]) ** (table["days"] / 365) - 1)
    return table


# Scratch area.
transactions = pd.read_csv("transactions.csv")
holdings = pd.read_csv("holdings.csv")
table = mwr_table(transactions, holdings, "2026-10-30")
print(table.round(4).to_string())
