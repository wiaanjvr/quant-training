import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUNDS = pd.read_csv("fund_prices.csv", parse_dates=["date"])
NAVS = FUNDS.pivot(index="date", columns="fund_id", values="nav")


def ends(freq):
    last = NAVS.index.to_series().groupby(NAVS.index.to_period(freq)).max()
    return list(last[(last >= "2023-12-01") & (last <= "2026-09-30")])


def reference(targets, dates):
    """Daily drift compounded between rebalances: w <- w (1 + r) / (1 + r_p), then |target - w| summed."""
    names = list(targets)
    r = NAVS[names].pct_change().fillna(0.0)
    target = np.array([targets[k] for k in names], float)
    out = {}
    for a, b in zip(dates[:-1], dates[1:]):
        w = target.copy()
        for day in r.index[(r.index > a) & (r.index <= b)]:
            step = r.loc[day].to_numpy()
            w = w * (1 + step) / (1 + w @ step)
        out[b] = np.abs(target - w).sum()
    return pd.Series(out)


def agree(s, targets, dates, label):
    got = s.call("rebalance_turnover", NAVS, targets, dates)
    ref = reference(targets, dates)
    expect.true(isinstance(got, pd.Series), f"`rebalance_turnover({label})` should return a Series indexed by rebalance date; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`rebalance_turnover({label})` should have one value for each rebalance after the first ({len(ref)}), indexed by its date.")
    expect.seq_close(list(got.to_numpy(float)), list(ref.to_numpy()), tol=1e-9, what=f"rebalance_turnover({label})")


@check("The 60/40 switch at each quarter end", concept="qr.backtest_engine",
       feedback="Between rebalances each fund's weight grows with its own NAV and the weights are renormalised; the "
       "turnover is the sum of |target - drifted weight| at the next rebalance.")
def quarterly(s):
    agree(s, {"MWEI": 0.6, "SGBE": 0.4}, ends("Q"), "navs, {'MWEI': 0.6, 'SGBE': 0.4}, quarter_ends")


@check("Three funds rebalanced monthly", concept="port.weight_drift",
       feedback="Use the funds named in the targets, whatever their number, and every pair of consecutive dates.")
def monthly(s):
    agree(s, {"HAEF": 0.5, "KGLD": 0.2, "SGBE": 0.3}, ends("M"), "navs, three_funds, month_ends")


@check("The NAVs are not changed", category="quality", concept="qr.backtest_engine",
       feedback="Compute growth into new objects.")
def no_mutation(s):
    s.expect_no_mutation("rebalance_turnover", NAVS.copy(), {"MWEI": 0.6, "SGBE": 0.4}, ends("Q"))
