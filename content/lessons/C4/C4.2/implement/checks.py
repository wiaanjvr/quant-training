import numpy as np
import pandas as pd

from qcheck import check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
TARGETS = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
YEAR = _nav[list(TARGETS.index)].pct_change().loc["2025-10-31":"2026-10-30"]
MONTH_ENDS = list(YEAR.index.to_series().groupby([YEAR.index.year, YEAR.index.month]).max())


def reference(returns, targets, rebalance_dates):
    """Piecewise buy-and-hold: between resets each holding's money compounds on its own (no daily loop over weights)."""
    resets = set(pd.to_datetime(list(rebalance_dates)))
    w = targets.reindex(returns.columns).to_numpy(dtype=float)
    value, gains, daily = 1.0, np.zeros(len(w)), []
    segment = []
    for date in returns.index:
        segment.append(date)
        if date in resets or date == returns.index[-1]:
            block = 1 + returns.loc[segment].to_numpy(dtype=float)
            held = value * w * np.cumprod(block, axis=0)               # each holding's money at each close
            totals = np.r_[value, held.sum(axis=1)]
            daily.extend(totals[1:] / totals[:-1] - 1)
            gains += held[-1] - value * w
            value = totals[-1]
            segment = []
    return pd.Series(daily, index=returns.index), pd.Series(gains, index=returns.columns)


def synthetic(n, seed, columns=("A", "B", "C", "D")):
    rng = np.random.default_rng(seed)
    data = rng.normal(0.0004, 0.012, (n, len(columns))) + rng.normal(0, 0.006, (n, 1))
    return pd.DataFrame(data, index=pd.bdate_range("2026-01-01", periods=n), columns=list(columns))


def series(s, returns, targets, dates, label):
    got = s.call("portfolio_returns", returns, targets, dates)
    expect.true(isinstance(got, pd.Series), f"`portfolio_returns({label})` should return a Series, but it returned {short(got)}.")
    expect.true(got.name == "portfolio", f"`portfolio_returns({label})` should be named 'portfolio'; its name is {got.name!r}.")
    expect.true(list(got.index) == list(returns.index),
                f"`portfolio_returns({label})` should have the same dates as `returns`; it has {len(got)} entries.")
    return got


def contrib(s, returns, targets, dates, label):
    got = s.call("contributions", returns, targets, dates)
    expect.true(isinstance(got, pd.Series), f"`contributions({label})` should return a Series, but it returned {short(got)}.")
    expect.true(list(got.index) == list(returns.columns),
                f"`contributions({label})` should be indexed by the holdings in column order {list(returns.columns)}; "
                f"it is indexed by {list(got.index)}.")
    return got


@check("Rebalanced every day, the portfolio is `returns @ targets`", concept="la.matrix_multiplication",
       feedback="If the weights are reset to the targets at every close, every morning starts at the targets, and each "
       "day's return is the dot product of the targets and that day's returns.")
def daily_rebalance(s):
    returns = synthetic(40, 20261209)
    targets = pd.Series({"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1})
    got = series(s, returns, targets, returns.index, "returns, targets, every date")
    expect.seq_close(got.to_numpy(), list(returns.to_numpy() @ targets.to_numpy()), tol=1e-14, what="portfolio_returns(..., every date)")


@check("Never rebalanced: each holding grows on its own", concept="port.weight_drift",
       feedback="With no rebalancing, each holding's money simply compounds, so the period's return is the sum of each "
       "starting weight times that holding's own growth, less one, and each holding contributes its starting weight "
       "times its own return. If the total differs, the weights are not drifting between days; if only the "
       "contributions differ, they are not weighted by the portfolio's growth.")
def buy_and_hold(s):
    returns = synthetic(120, 20261210)
    targets = pd.Series({"A": 0.25, "B": 0.25, "C": 0.25, "D": 0.25})
    got = series(s, returns, targets, [], "returns, targets, []")
    growth = (1 + returns).prod()
    expect.close(float((1 + got).prod() - 1), float((targets * growth).sum() - 1), kind="closed_form",
                 what="compound return of portfolio_returns(returns, targets, [])")
    parts = contrib(s, returns, targets, [], "returns, targets, []")
    expect.seq_close(parts.to_numpy(), list(targets * (growth - 1)), tol=1e-12, what="contributions(returns, targets, [])")


@check("The balanced model in dollars, rebalanced monthly", concept="port.portfolio_return",
       feedback="Earn each day at the morning's weights, drift them overnight, and reset them to the targets at the close "
       "of each month's last date.")
def balanced(s):
    ref, ref_contrib = reference(YEAR, TARGETS, MONTH_ENDS)
    got = series(s, YEAR, TARGETS, MONTH_ENDS, "returns, targets, month_ends")
    expect.seq_close(got.to_numpy(), list(ref), tol=1e-12, what="portfolio_returns(returns, targets, month_ends)")
    expect.seq_close(contrib(s, YEAR, TARGETS, MONTH_ENDS, "returns, targets, month_ends").to_numpy(), list(ref_contrib),
                     tol=1e-12, what="contributions(returns, targets, month_ends)")


@check("Contributions add up to the compound return", category="numerical", concept="port.contribution",
       feedback="Summing weight times return over the days adds up the daily returns, not their compound. Weight each "
       "day's gain by how much the portfolio had grown by that morning, and the contributions add up exactly.")
def adds_up(s):
    returns = synthetic(250, 20261211)
    targets = pd.Series({"A": 0.1, "B": 0.2, "C": 0.3, "D": 0.4})
    dates = returns.index[::21]
    total = float((1 + series(s, returns, targets, dates, "returns, targets, dates")).prod() - 1)
    parts = contrib(s, returns, targets, dates, "returns, targets, dates")
    expect.close(float(parts.sum()), total, tol=1e-12, what="contributions(...).sum()")
    expect.seq_close(parts.to_numpy(), list(reference(returns, targets, dates)[1]), tol=1e-12, what="contributions(returns, targets, dates)")


@check("One day: a contribution is weight times return", category="edge", concept="port.contribution",
       feedback="Over a single day there is no compounding, so each holding contributes its target weight times its return.")
def one_day(s):
    returns = synthetic(1, 20261212)
    targets = pd.Series({"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1})
    got = contrib(s, returns, targets, [], "one_day, targets, []")
    expect.seq_close(got.to_numpy(), list(targets.to_numpy() * returns.iloc[0].to_numpy()), tol=1e-15, what="contributions(one_day, ...)")


@check("Targets are matched to holdings by name", category="edge", concept="fin.portfolio_weights",
       feedback="The targets' order may differ from the columns'. Line them up by label (`targets.reindex(returns.columns)`), "
       "never by position.")
def by_name(s):
    shuffled = TARGETS[["KGLD", "MWEI", "SGBE"]]
    ref, _ = reference(YEAR, TARGETS, MONTH_ENDS)
    got = series(s, YEAR, shuffled, MONTH_ENDS, "returns, targets_in_another_order, month_ends")
    expect.seq_close(got.to_numpy(), list(ref), tol=1e-12, what="portfolio_returns(returns, targets_in_another_order, month_ends)")


@check("Rebalance dates may be a list, a set or a DatetimeIndex", category="edge", concept="port.weight_drift",
       feedback="Treat `rebalance_dates` as a collection of dates and test membership against it, whatever its type.")
def date_types(s):
    returns = synthetic(60, 20261213)
    targets = pd.Series({"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1})
    dates = returns.index[[9, 29, 49]]
    ref, _ = reference(returns, targets, dates)
    for form, label in ((list(dates), "a list"), (set(dates), "a set"), (pd.DatetimeIndex(dates), "a DatetimeIndex")):
        got = series(s, returns, targets, form, f"returns, targets, dates as {label}")
        expect.seq_close(got.to_numpy(), list(ref), tol=1e-12, what=f"portfolio_returns(..., dates as {label})")


@check("Inputs are left unchanged", category="quality", concept="port.portfolio_return",
       feedback="Work on copies or new arrays; never write into the returns or the targets you were given.")
def no_mutation(s):
    s.expect_no_mutation("portfolio_returns", YEAR.copy(), TARGETS.copy(), list(MONTH_ENDS))
    s.expect_no_mutation("contributions", YEAR.copy(), TARGETS.copy(), list(MONTH_ENDS))
