import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
_rate = {(d, c): v for d, c, v in zip(FX["date"], FX["currency"], FX["usd_per_unit"])}
_d = pd.Series(NAV.index, index=NAV.index)
MONTH_ENDS = list(_d.groupby([NAV.index.year, NAV.index.month]).max())
CAUTIOUS = pd.Series({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10})
GROWTH = pd.Series({"KGLD": 0.05, "SGBE": 0.10, "MWEI": 0.85})


def ref_base(nav, base):
    """Row by row: (P_t / P_{t-1}) x (dollar price in base at t / at t-1) - 1."""
    def per_dollar(d):
        return 1.0 if base == "USD" else 1.0 / _rate[(d, base)]
    out = {}
    for prev, d in zip(nav.index[:-1], nav.index[1:]):
        out[d] = {f: nav.at[d, f] / nav.at[prev, f] * per_dollar(d) / per_dollar(prev) - 1 for f in nav.columns}
    return pd.DataFrame(out).T[list(nav.columns)]


def ref_portfolio(returns, targets, rebalance):
    """Track money in each holding; the portfolio return is the change in total money."""
    money = {h: float(targets.get(h, 0.0)) for h in returns.columns}
    rebalance = set(pd.DatetimeIndex(rebalance))
    start_total, out, gains = 1.0, [], {h: 0.0 for h in returns.columns}
    for d in returns.index:
        before = sum(money.values())
        for h in returns.columns:
            gain = money[h] * returns.at[d, h]
            gains[h] += gain
            money[h] += gain
        after = sum(money.values())
        out.append(after / before - 1)
        if d in rebalance:
            money = {h: after * float(targets.get(h, 0.0)) for h in returns.columns}
    return pd.Series(out, index=returns.index), pd.Series({h: gains[h] / start_total for h in returns.columns})


RAND = ref_base(NAV[["MWEI", "SGBE", "KGLD"]], "ZAR")
MODEL, CONTRIB = ref_portfolio(RAND, CAUTIOUS, MONTH_ENDS)


def faulty_contributions(returns, targets, rebalance_dates):
    targets = targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    weights, total = targets.copy(), np.zeros(len(targets))
    rebalance = set(pd.DatetimeIndex(rebalance_dates))
    for date, r in zip(returns.index, returns.to_numpy(float)):
        day = float(weights @ r)
        total += weights * r
        weights = weights * (1 + r) / (1 + day)
        if date in rebalance:
            weights = targets.copy()
    return pd.Series(total, index=returns.columns)


def faulty_twr(values, flows):
    return float(values.iloc[-1] / values.iloc[0] - 1)


@check("log_returns: ln(P_t / P_t-1)", concept="port.log_returns",
       feedback="Log returns are the logarithm of each price over the one before, from the second date; they add over time.")
def logs(s):
    prices = NAV["KGLD"]
    got = s.call("log_returns", prices)
    expect.equal(len(got), len(prices) - 1, what="len(log_returns(kgld_nav))")
    expect.close(float(np.sum(got)), math.log(prices.iloc[-1] / prices.iloc[0]), tol=1e-10, what="log_returns(kgld_nav).sum()")
    expect.close(float(got.iloc[0]), math.log(prices.iloc[1] / prices.iloc[0]), kind="closed_form", what="log_returns(kgld_nav).iloc[0]")


@check("base_returns: dollar returns in rand", concept="fin.fx_return",
       feedback="A rand investor's return compounds the fund's dollar return with the change in the rand price of a dollar, "
       "1 / usd_per_unit of ZAR, between the same two dates: (1 + r_usd) x (S_t / S_t-1) - 1.")
def base(s):
    got = s.call("base_returns", NAV[["MWEI", "SGBE", "KGLD"]], FX, "ZAR")
    expect.true(isinstance(got, pd.DataFrame), f"`base_returns(...)` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(len(got), len(RAND), what='len(base_returns(nav, fx_rates, "ZAR"))')
    for day in ("2023-11-02", "2025-04-24", "2026-10-30"):
        for fund in ("MWEI", "KGLD"):
            expect.close(got.loc[day, fund], RAND.loc[day, fund], kind="closed_form", what=f'base_returns(nav, fx_rates, "ZAR").loc[{day}, "{fund}"]')


@check("portfolio_returns: drift, then rebalance at month ends", concept="port.portfolio_return",
       feedback="Each day earns the morning's weights times the holdings' returns; weights then drift, and are reset to "
       "the targets at the close of each rebalance date.")
def portfolio(s):
    got = s.call("portfolio_returns", RAND, CAUTIOUS, MONTH_ENDS)
    expect.true(isinstance(got, pd.Series), f"`portfolio_returns(...)` should return a Series, but it returned {short(got)}.")
    expect.close(float((1 + got).prod() - 1), float((1 + MODEL).prod() - 1), kind="closed_form", what="the compound return of portfolio_returns(...)")
    expect.close(float(got.loc["2024-04-30"]), float(MODEL.loc["2024-04-30"]), kind="closed_form", what="portfolio_returns(...).loc[2024-04-30]")


@check("contributions add up to the compound return", concept="port.contribution",
       feedback="A holding's contribution is the money it gained over the period as a share of the starting value: each "
       "day's weighted return scaled by the portfolio's growth up to that morning.")
def contrib(s):
    got = s.call("contributions", RAND, CAUTIOUS, MONTH_ENDS)
    expect.true(isinstance(got, pd.Series), f"`contributions(...)` should return a Series, but it returned {short(got)}.")
    expect.equal(list(got.index), list(RAND.columns), what="list(contributions(...).index)")
    for fund in RAND.columns:
        expect.close(got[fund], CONTRIB[fund], kind="closed_form", what=f'contributions(...)["{fund}"]')


@check("time_weighted_return: flows are not performance", concept="port.twr",
       feedback="Each day's factor is (value - flow) / the previous value; the first date's flow is the opening investment.")
def twr(s):
    values = pd.Series([1000.0, 1040.0, 1560.0, 1500.0, 1210.0, 1260.0])
    flows = pd.Series([1000.0, 0.0, 500.0, 0.0, -300.0, 0.0])
    expected = (1040 / 1000) * (1060 / 1040) * (1500 / 1560) * (1510 / 1500) * (1260 / 1210) - 1
    expect.close(s.call("time_weighted_return", values, flows), expected, kind="closed_form", what="time_weighted_return(values, flows)")


@check("Your tests pass on the library", category="quality", concept="se.unit_tests",
       feedback="A test that fails on correct code asserts something that is not true. Use cases small enough to work out by hand.")
def tests_pass(s):
    s.expect_tests_pass()


@check("Your tests catch contributions that do not add up", category="quality", concept="se.unit_tests",
       feedback="Summing each day's weighted returns totals the arithmetic sum of daily portfolio returns, not the compound "
       "return. A test whose weights drift over a few days, comparing the contributions' sum with the compound return, catches it.")
def tests_catch_contributions(s):
    s.expect_tests_catch("contributions", faulty_contributions, "adds up the daily weighted returns")


@check("Your tests catch a return that counts deposits", category="quality", concept="se.unit_tests",
       feedback="A time-weighted return that ignores flows calls a deposit a gain. Test an account that grows only because "
       "money arrived.")
def tests_catch_twr(s):
    s.expect_tests_catch("time_weighted_return", faulty_twr, "counts flows as performance")


@check("Nothing passed in is changed", category="quality", concept="port.portfolio_return",
       feedback="Copy before reshaping; never sort, fill or add columns to the caller's tables.")
def no_mutation(s):
    s.expect_no_mutation("portfolio_returns", RAND.copy(), CAUTIOUS.copy(), list(MONTH_ENDS))
    s.expect_no_mutation("base_returns", NAV[["MWEI"]].copy(), FX.copy(), "GBP")


@check("Hidden check", hidden=True, category="correctness", concept="port.portfolio_return",
       feedback="A hidden check builds another model in another currency, with targets listed in a different order from "
       "the columns and rebalancing only at quarter ends. Weights must be matched to holdings by name, and rebalance "
       "dates taken from the argument.")
def other_model(s):
    nav = NAV[["MWEI", "SGBE", "KGLD"]]
    gbp = ref_base(nav, "GBP")
    quarters = [d for d in MONTH_ENDS if d.month in (3, 6, 9, 12)]
    ref, ref_c = ref_portfolio(gbp, GROWTH, quarters)
    got = s.call("portfolio_returns", s.call("base_returns", nav, FX, "GBP"), GROWTH, quarters)
    expect.close(float((1 + got).prod() - 1), float((1 + ref).prod() - 1), kind="closed_form", what="the growth model in sterling")
    got_c = s.call("contributions", gbp, GROWTH, quarters)
    expect.close(float(got_c["SGBE"]), float(ref_c["SGBE"]), kind="closed_form", what="the growth model's SGBE contribution")


@check("Hidden check", hidden=True, category="edge", concept="fin.fx_return",
       feedback="A hidden check asks for returns in dollars. The dollar price of a dollar is always 1, so the base "
       "returns are the funds' own returns; there is no USD column in the exchange-rate file.")
def usd(s):
    got = s.call("base_returns", NAV[["SGBE", "HAEF"]], FX, "USD")
    expect.close(float(got.loc["2025-06-02", "HAEF"]), float(NAV.at[pd.Timestamp("2025-06-02"), "HAEF"] / NAV["HAEF"].shift(1).loc["2025-06-02"] - 1),
                 kind="closed_form", what="base returns in dollars")


@check("Hidden check", hidden=True, category="edge", concept="port.twr",
       feedback="A hidden check uses an account with a withdrawal that leaves a small balance and a deposit on the last "
       "day. Each flow is taken out of its own day's value before that day's factor is formed.")
def twr_edges(s):
    values = pd.Series([500.0, 520.0, 30.0, 31.0, 1031.0])
    flows = pd.Series([500.0, 0.0, -495.0, 0.0, 1000.0])
    expected = (520 / 500) * (525 / 520) * (31 / 30) * (31 / 31) - 1
    expect.close(s.call("time_weighted_return", values, flows), expected, kind="closed_form", what="a hidden account")
