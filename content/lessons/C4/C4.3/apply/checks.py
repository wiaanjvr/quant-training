import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
SEC = pd.read_csv("securities.csv")
WEIGHTS = pd.read_csv("okafor_weights.csv").set_index("ticker")["weight"]
ROWS = ["daily, 3 years", "daily, last year", "weekly, 3 years", "monthly, 3 years"]
_CCY = dict(zip(SEC["ticker"], SEC["currency"]))
_RATE = {(r.date, r.currency): r.usd_per_unit for r in FX.itertuples()}


def reference_closes(tickers):
    """Row by row from dictionaries: close x rate of the listing currency on that date."""
    out = {}
    for r in PRICES[PRICES["ticker"].isin(tickers)].itertuples():
        rate = 1.0 if _CCY[r.ticker] == "USD" else _RATE[(r.date, _CCY[r.ticker])]
        out.setdefault(r.ticker, {})[r.date] = r.close * rate
    return pd.DataFrame(out)[list(tickers)].sort_index()


def ref_vol(returns, w, per_year):
    x = returns.to_numpy()
    centred = x - x.mean(axis=0)
    cov = centred.T @ centred / (len(x) - 1) * per_year
    v = w.reindex(returns.columns).to_numpy()
    return float(np.sqrt(v @ cov @ v))


def reference_table(closes, w):
    daily = closes.iloc[1:] / closes.shift(1).iloc[1:].to_numpy() - 1
    last = daily[daily.index > closes.index[-1] - pd.DateOffset(years=1)]
    week_end = {}
    month_end = {}
    for d in closes.index:
        week_end[d + pd.Timedelta(days=(4 - d.weekday()) % 7)] = d
        month_end[(d.year, d.month)] = d
    out = {}
    for name, keep, per_year in (("weekly, 3 years", sorted(week_end.values()), 52),
                                 ("monthly, 3 years", sorted(month_end.values()), 12)):
        c = closes.loc[keep]
        out[name] = (pd.DataFrame(c.to_numpy()[1:] / c.to_numpy()[:-1] - 1, columns=closes.columns), per_year)
    cases = {"daily, 3 years": (daily, 252), "daily, last year": (last, 252), **out}
    return {k: (ref_vol(r, w, p), len(r)) for k, (r, p) in cases.items()}


CLOSES = reference_closes(list(WEIGHTS.index))
REF = reference_table(CLOSES, WEIGHTS)


def table(s, closes, w, label):
    got = s.call("risk_table", closes, w)
    expect.true(isinstance(got, pd.DataFrame), f"`risk_table({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.index) == ROWS, f"`risk_table({label})` should be indexed by {ROWS}; it is indexed by {list(got.index)}.")
    expect.true({"volatility", "returns", "standard_error"} <= set(got.columns),
                f"`risk_table({label})` should have the columns volatility, returns and standard_error; it has {list(got.columns)}.")
    return got


@check("The trust's shares in dollars", concept="fin.fx_return",
       feedback="Multiply each close by the usd_per_unit of the share's listing currency on the same date (1 for dollar "
       "shares), and keep the columns in the order of the tickers given.")
def closes(s):
    got = s.call("usd_closes", PRICES, FX, SEC, list(WEIGHTS.index))
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == list(WEIGHTS.index),
                f"`usd_closes(..., tickers)` should have one column per ticker, in the order given; it returned {short(got)}.")
    expect.true(len(got) == len(CLOSES), f"`usd_closes(...)` should have {len(CLOSES)} dates; it has {len(got)}.")
    for t in ("ELB", "FEL", WEIGHTS.index[0]):
        expect.seq_close(got[t].to_numpy(), list(CLOSES[t]), tol=1e-9, what=f"usd_closes(...)['{t}']")


@check("A sterling share converts at that day's sterling rate", category="edge", concept="fin.fx_return",
       feedback="usd_per_unit is dollars per pound, so a sterling close in dollars is the close times the rate, not "
       "divided by it.")
def sterling(s):
    gbp = [t for t in WEIGHTS.index if _CCY[t] == "GBP"][:2]
    got = s.call("usd_closes", PRICES, FX, SEC, gbp)
    ref = reference_closes(gbp)
    for t in gbp:
        expect.seq_close(got[t].to_numpy(), list(ref[t]), tol=1e-9, what=f"usd_closes(..., {gbp})['{t}']")


@check("The trust's four volatilities", concept="port.estimation_window",
       feedback="Each row is the portfolio volatility from one set of returns: every daily return, the daily returns of the "
       "last year, the weekly returns and the monthly returns, annualised by 252, 252, 52 and 12.")
def volatilities(s):
    got = table(s, CLOSES, WEIGHTS, "closes, weights")
    for row in ROWS:
        expect.close(float(got.loc[row, "volatility"]), REF[row][0], rel=1e-9, what=f"risk_table(...).loc['{row}', 'volatility']")


@check("The number of returns and the standard errors", concept="port.estimation_window",
       feedback="Count the returns each row used (782, 261, 156 and 35 for the trust); the standard error is the "
       "volatility over the square root of 2 x (returns - 1).")
def errors(s):
    got = table(s, CLOSES, WEIGHTS, "closes, weights")
    for row in ROWS:
        vol, n = REF[row]
        expect.equal(int(got.loc[row, "returns"]), n, what=f"risk_table(...).loc['{row}', 'returns']")
        expect.close(float(got.loc[row, "standard_error"]), vol / math.sqrt(2 * (n - 1)), rel=1e-9,
                     what=f"risk_table(...).loc['{row}', 'standard_error']")


@check("Another portfolio, weights in another order", category="edge", concept="la.quadratic_forms",
       feedback="Nothing in the table is specific to the trust: any closes and any weights, matched to the columns by "
       "name.")
def another(s):
    tickers = ["ABE", "GRB", "SLP", "CPM", "AMM", "VRC"]
    w = pd.Series({"VRC": 0.10, "AMM": 0.15, "CPM": 0.15, "SLP": 0.20, "GRB": 0.25, "ABE": 0.15})
    c = reference_closes(tickers)
    ref = reference_table(c, w)
    got = table(s, c, w, "six_share_closes, weights")
    for row in ROWS:
        expect.close(float(got.loc[row, "volatility"]), ref[row][0], rel=1e-9, what=f"risk_table(six shares).loc['{row}', 'volatility']")


@check("Nothing passed in is changed", category="quality", concept="port.portfolio_variance",
       feedback="Pivot, filter and resample into new objects; never add a column to the tables you were given.")
def no_mutation(s):
    s.expect_no_mutation("usd_closes", PRICES.copy(), FX.copy(), SEC.copy(), ["ELB", "FEL"])
    s.expect_no_mutation("risk_table", CLOSES.copy(), WEIGHTS.copy())


@check("Dollar shares are not converted", category="edge", concept="fin.fx_return",
       feedback="A share listed in dollars needs no conversion: its dollar close is its close.")
def dollars(s):
    usd = [t for t in WEIGHTS.index if _CCY[t] == "USD"][:3]
    got = s.call("usd_closes", PRICES, FX, SEC, usd)
    raw = PRICES[PRICES["ticker"].isin(usd)].pivot(index="date", columns="ticker", values="close")
    for t in usd:
        expect.seq_close(got[t].to_numpy(), list(raw[t]), tol=1e-12, what=f"usd_closes(..., {usd})['{t}']")
