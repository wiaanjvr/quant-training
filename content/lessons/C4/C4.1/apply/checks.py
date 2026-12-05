import math
from collections import defaultdict

import numpy as np
import pandas as pd

from qcheck import check, expect, short

TX = pd.read_csv("transactions.csv", parse_dates=["date"])
PX = pd.read_csv("prices.csv", parse_dates=["date"])
_CLOSE = {(r.date, r.ticker): r.close for r in PX.itertuples()}
_DATES = sorted(PX["date"].unique())


def replay(transactions, account_id):
    """Reference history from a loop over the account's transactions, day by day (no pivots)."""
    rows = transactions[transactions["account_id"] == account_id].sort_values("transaction_id")
    by_day = defaultdict(list)
    for r in rows.itertuples():
        by_day[r.date].append(r)
    first = rows["date"].min()
    cash, held = 0.0, defaultdict(float)
    out = []
    for d in [d for d in _DATES if d >= first]:
        flow = 0.0
        for r in by_day.get(d, []):
            cash += r.amount
            if r.type == "BUY":
                held[r.ticker] += r.quantity
            elif r.type == "SELL":
                held[r.ticker] -= r.quantity
            elif r.type in ("DEPOSIT", "WITHDRAWAL"):
                flow += r.amount
        out.append((d, cash + sum(q * _CLOSE[(d, t)] for t, q in held.items() if q), flow))
    return pd.DataFrame(out, columns=["date", "value", "flow"]).set_index("date")


def reference_performance(h):
    v, f = h["value"].to_numpy(), h["flow"].to_numpy()
    twr = 1.0
    for t in range(1, len(v)):
        twr *= (v[t] - f[t]) / v[t - 1]
    twr -= 1
    days = (h.index[-1] - h.index[0]).days
    years = np.array([(d - h.index[0]).days / 365 for d in h.index])
    cash = -f.astype(float)
    cash[0] = -v[0]
    cash[-1] += v[-1]

    def npv(m):
        return float(np.sum(cash / (1 + m) ** years))

    low, high = -0.9, 5.0
    for _ in range(200):                       # bisection: an independent root finder
        mid = (low + high) / 2
        if (npv(low) > 0) == (npv(mid) > 0):
            low = mid
        else:
            high = mid
    return {"growth": v[-1] / v[0] - 1, "twr": twr, "twr_annual": (1 + twr) ** (365 / days) - 1, "mwr": (low + high) / 2}


REF9 = replay(TX, "ACC0009")


def history(s, account_id):
    got = s.call("account_history", TX, PX, account_id)
    label = f"account_history(transactions, prices, \"{account_id}\")"
    expect.true(isinstance(got, pd.DataFrame), f"`{label}` should return a DataFrame, but it returned {short(got)}.")
    expect.true({"value", "flow"} <= set(got.columns),
                f"`{label}` should have the columns 'value' and 'flow'; it has {list(got.columns)}.")
    return got, label


def history_ok(s, account_id, ref):
    got, label = history(s, account_id)
    expect.true(len(got) == len(ref) and list(pd.to_datetime(got.index)) == list(ref.index),
                f"`{label}` should have one row per price date from {ref.index[0].date()} to {ref.index[-1].date()} "
                f"({len(ref)} rows); it has {len(got)}, from {short(got.index[0]) if len(got) else 'nothing'}.")
    expect.seq_close(got["value"].to_numpy(dtype=float), list(ref["value"]), tol=0.005, what=f"{label}['value']")
    expect.seq_close(got["flow"].to_numpy(dtype=float), list(ref["flow"]), tol=0.005, what=f"{label}['flow']")


def perf(s, h, label):
    got = s.call("performance", h)
    expect.true(isinstance(got, dict) and {"growth", "twr", "twr_annual", "mwr"} <= set(got),
                f"`performance({label})` should return a dict with 'growth', 'twr', 'twr_annual' and 'mwr', but it "
                f"returned {short(got)}.")
    return got


@check("ACC0009's daily values and flows", concept="port.twr",
       feedback="Value is cash (the running sum of every amount) plus each position's quantity times that day's close. "
       "Only deposits and withdrawals are flows; dividends and fees change the cash but are not flows.")
def acc9_history(s):
    history_ok(s, "ACC0009", REF9)


@check("An account that opened later starts on its own first date", category="edge", concept="port.twr",
       feedback="The history begins on the account's first transaction date, not on the first date in the price table: "
       "before it opened, the account had no value to measure a return against. As for ACC0009, only deposits and "
       "withdrawals are flows.")
def later_account(s):
    history_ok(s, "ACC0056", replay(TX, "ACC0056"))


@check("ACC0009's growth, TWR and MWR", concept="port.twr",
       feedback="growth = last value / first value - 1. The TWR chains (value - flow) / previous value over every day "
       "after the first. Annualise it with 365 / calendar days. The MWR is the ACT/365 rate at which the client's "
       "flows (minus each flow, the opening value at time zero, the last value at the end) have zero present value.")
def acc9_performance(s):
    got = perf(s, REF9.copy(), "acc0009_history")
    ref = reference_performance(REF9)
    for key in ("growth", "twr", "twr_annual"):
        expect.close(got[key], ref[key], kind="closed_form", what=f"performance(acc0009_history)['{key}']")
    expect.close(got["mwr"], ref["mwr"], kind="numerical", what="performance(acc0009_history)['mwr']")


@check("Four half-yearly valuations, by hand", concept="port.arithmetic_geometric",
       feedback="Period by period: (value - flow) / previous value. A deposit of 100,000 at the second valuation is not "
       "a gain, and the annual figure uses the 546 calendar days between the first and last dates.")
def by_hand(s):
    dates = pd.to_datetime(["2025-01-06", "2025-07-07", "2026-01-05", "2026-07-06"])
    h = pd.DataFrame({"value": [200_000.0, 304_000.0, 301_000.0, 307_020.0], "flow": [200_000.0, 100_000.0, 0.0, 0.0]},
                     index=dates)
    got = perf(s, h, "half_yearly")
    twr = (204_000 / 200_000) * (301_000 / 304_000) * (307_020 / 301_000) - 1
    expect.close(got["twr"], twr, kind="closed_form", what="performance(half_yearly)['twr']")
    expect.close(got["growth"], 307_020 / 200_000 - 1, kind="closed_form", what="performance(half_yearly)['growth']")
    expect.close(got["twr_annual"], (1 + twr) ** (365 / 546) - 1, kind="closed_form", what="performance(half_yearly)['twr_annual']")


@check("Dividends and fees stay inside the return", category="edge", concept="fin.total_return",
       feedback="A dividend is income the holdings earned and a fee is a cost of the service: both belong in the return. "
       "Only DEPOSIT and WITHDRAWAL rows are flows, so the dividend raises the TWR and the fee lowers it.")
def income_and_fees(s):
    dates = pd.to_datetime(["2026-03-02", "2026-03-03", "2026-03-04"])
    tx = pd.DataFrame({
        "transaction_id": ["X1", "X2", "X3", "X4"], "account_id": ["TEST"] * 4,
        "date": [dates[0], dates[0], dates[1], dates[2]],
        "type": ["DEPOSIT", "BUY", "DIVIDEND", "FEE"], "ticker": [None, "AAA", "AAA", None],
        "quantity": [np.nan, 1_000.0, 1_000.0, np.nan], "price": [np.nan, 100.0, 2.0, np.nan],
        "amount": [100_000.0, -100_000.0, 2_000.0, -500.0], "currency": ["USD"] * 4,
    })
    px = pd.DataFrame({"date": list(dates), "ticker": ["AAA"] * 3, "close": [100.0, 101.0, 99.0], "volume": [1] * 3})
    h = s.call("account_history", tx, px, "TEST")
    expect.seq_close(np.asarray(h["value"], dtype=float), [100_000.0, 103_000.0, 100_500.0], tol=0.005,
                     what="account_history(test_transactions, test_prices, 'TEST')['value']")
    expect.seq_close(np.asarray(h["flow"], dtype=float), [100_000.0, 0.0, 0.0], tol=0.005,
                     what="account_history(test_transactions, test_prices, 'TEST')['flow']")
    got = perf(s, h, "test_history")
    expect.close(got["twr"], 100_500 / 100_000 - 1, kind="closed_form", what="performance(test_history)['twr']")


@check("With only an opening deposit, the MWR equals the annualised TWR", category="numerical", concept="port.twr",
       feedback="When the client never adds or withdraws, their money and the manager's record are the same thing, so "
       "the two returns must agree once both are on ACT/365.")
def single_flow(s):
    dates = pd.bdate_range("2025-01-02", periods=300)
    rng = np.random.default_rng(20261204)
    values = 500_000 * np.cumprod(1 + rng.normal(0.0004, 0.01, 300))
    h = pd.DataFrame({"value": values, "flow": np.r_[values[0], np.zeros(299)]}, index=dates)
    got = perf(s, h, "one_flow_history")
    expect.close(got["mwr"], got["twr_annual"], kind="numerical", what="performance(one_flow_history)['mwr']")


@check("The tables passed in are not changed", category="quality", concept="port.twr",
       feedback="Filter, pivot and group into new objects; never add a column to `transactions` or `prices`.")
def no_mutation(s):
    s.expect_no_mutation("account_history", TX.copy(), PX.copy(), "ACC0037")
