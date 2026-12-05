import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
SECURITIES = pd.read_csv("securities.csv")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
FUNDAMENTALS = pd.read_csv("fundamentals.csv")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
COLUMNS = ["currency", "vendor_beta", "beta_usd", "beta_cc", "required_return"]


def reference(prices, securities, fx, fundamentals, index_levels, rf):
    """Row by row: dicts of closes and rates per date, weights from the previous date's dollar values."""
    cur = dict(zip(securities["ticker"], securities["currency"]))
    shares = dict(zip(fundamentals.loc[fundamentals["fiscal_year"] == 2025, "ticker"],
                      fundamentals.loc[fundamentals["fiscal_year"] == 2025, "shares_m"]))
    rate = {(d, c): v for d, c, v in zip(fx["date"], fx["currency"], fx["usd_per_unit"])}
    close = {(d, t): v for d, t, v in zip(prices["date"], prices["ticker"], prices["close"])}
    dates = sorted(prices["date"].unique())
    tickers = sorted(prices["ticker"].unique())

    def usd_rate(d, t):
        return 1.0 if cur[t] == "USD" else rate[(d, cur[t])]

    cc = {}
    for prev, d in zip(dates[:-1], dates[1:]):
        values = {t: shares[t] * close[(prev, t)] * usd_rate(prev, t) for t in tickers}
        total = sum(values.values())
        cc[d] = sum(values[t] / total * (close[(d, t)] / close[(prev, t)] - 1) for t in tickers)
    cc = pd.Series(cc)
    m_ex = (index_levels.pct_change() - rf).dropna()

    def slope(y, x):
        common = y.index.intersection(x.index)
        y, x = y[common].to_numpy(), x[common].to_numpy()
        ok = ~(np.isnan(y) | np.isnan(x))
        return np.polyfit(x[ok], y[ok], 1)[0]

    rows = {}
    for t in tickers:
        usd_ret = pd.Series({d: close[(d, t)] * usd_rate(d, t) / (close[(p, t)] * usd_rate(p, t)) - 1 - rf.get(d, np.nan)
                             for p, d in zip(dates[:-1], dates[1:])})
        loc_ret = pd.Series({d: close[(d, t)] / close[(p, t)] - 1 for p, d in zip(dates[:-1], dates[1:])})
        b_usd = slope(usd_ret, m_ex)
        rows[t] = {"currency": cur[t], "vendor_beta": float(securities.set_index("ticker").loc[t, "beta"]),
                   "beta_usd": b_usd, "beta_cc": slope(loc_ret, cc),
                   "required_return": 252 * rf.sort_index().iloc[-1] + 0.05 * b_usd}
    return cc, pd.DataFrame(rows).T


CC, TABLE = reference(PRICES, SECURITIES, FX, FUNDAMENTALS, INDEX, RF)
_SUB = ["ABE", "AMM", "BRE", "GRB", "QLN"]
_P5 = PRICES[PRICES["ticker"].isin(_SUB)].reset_index(drop=True)
_S5 = SECURITIES[SECURITIES["ticker"].isin(_SUB)].reset_index(drop=True)
CC5, TABLE5 = reference(_P5, _S5, FX, FUNDAMENTALS, INDEX, RF)


def table(s, *args, label="prices, securities, fx_rates, fundamentals, index_levels, risk_free"):
    got = s.call("beta_table", *args)
    expect.true(isinstance(got, pd.DataFrame), f"`beta_table({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.columns), COLUMNS, what=f"list(beta_table({label}).columns)")
    return got


def column_close(got, ref, column, label, kind="numerical"):
    for ticker in ref.index:
        expect.close(got.loc[ticker, column], float(ref.loc[ticker, column]), kind=kind, what=f'beta_table({label}).loc["{ticker}", "{column}"]')


@check("constant_currency_returns: yesterday's weights, today's local returns", concept="port.beta_estimation",
       feedback="Weight each share by its dollar market value at the previous close (FY2025 shares x close x usd_per_unit) "
       "and apply the weights to its local-currency return. Weights from the same day's closes use a price that was "
       "not known when the day began.")
def cc_returns(s):
    got = s.call("constant_currency_returns", PRICES, SECURITIES, FX, FUNDAMENTALS)
    expect.true(isinstance(got, pd.Series), f"`constant_currency_returns(...)` should return a Series, but it returned {short(got)}.")
    expect.equal(len(got), len(CC), what="len(constant_currency_returns(...))")
    for day in ["2023-11-02", "2024-03-15", "2025-10-13", "2026-10-30"]:
        expect.close(got.loc[pd.Timestamp(day)], CC.loc[pd.Timestamp(day)], tol=1e-10, what=f"constant_currency_returns(...)[{day}]")


@check("The table's shape: sixty tickers in order, five columns", concept="port.beta_estimation",
       feedback="Index by ticker in alphabetical order, with exactly the columns currency, vendor_beta, beta_usd, beta_cc "
       "and required_return, in that order.")
def shape(s):
    got = table(s, PRICES, SECURITIES, FX, FUNDAMENTALS, INDEX, RF)
    expect.equal(list(got.index), list(TABLE.index), what="list(beta_table(...).index)")
    for ticker in ["AMM", "BWS", "THB"]:
        expect.equal(got.loc[ticker, "currency"], TABLE.loc[ticker, "currency"], what=f'beta_table(...).loc["{ticker}", "currency"]')
        expect.close(got.loc[ticker, "vendor_beta"], TABLE.loc[ticker, "vendor_beta"], tol=1e-12, what=f'beta_table(...).loc["{ticker}", "vendor_beta"]')


@check("beta_usd: dollar excess returns on the index's excess returns", concept="port.beta_estimation",
       feedback="Convert each close to dollars with the same day's usd_per_unit before taking returns, subtract the same "
       "day's risk-free return from both the share and the index, and regress with an intercept.")
def beta_usd(s):
    got = table(s, PRICES, SECURITIES, FX, FUNDAMENTALS, INDEX, RF)
    column_close(got, TABLE, "beta_usd", "...")


@check("beta_cc: local returns on the constant-currency index", concept="port.beta_estimation",
       feedback="This beta pairs each share's local-currency return with the constant-currency index's return, without "
       "a risk-free rate: a rand share against a rand-free index, a pound share against a pound-free one.")
def beta_cc(s):
    got = table(s, PRICES, SECURITIES, FX, FUNDAMENTALS, INDEX, RF)
    column_close(got, TABLE, "beta_cc", "...")


@check("required_return: the security market line", concept="port.security_market_line",
       feedback="The CAPM's required return for a dollar investor: the latest USD 3M yield (the last risk-free return times "
       "252, as a yield, not a daily return) plus beta_usd times the 5% equity risk premium.")
def required(s):
    got = table(s, PRICES, SECURITIES, FX, FUNDAMENTALS, INDEX, RF)
    column_close(got, TABLE, "required_return", "...", kind="closed_form")


@check("Any set of shares", category="edge", concept="port.beta_estimation",
       feedback="Nothing may assume sixty shares or particular tickers: with five shares, the constant-currency index is "
       "built from those five, weighted among themselves, and every beta follows the same rules as for sixty.")
def subset(s):
    got = s.call("constant_currency_returns", _P5, _S5, FX, FUNDAMENTALS)
    expect.close(got.loc[pd.Timestamp("2024-08-05")], CC5.loc[pd.Timestamp("2024-08-05")], tol=1e-10,
                 what="constant_currency_returns(...)[2024-08-05] for five shares")
    got = table(s, _P5, _S5, FX, FUNDAMENTALS, INDEX, RF, label="five shares' data")
    column_close(got, TABLE5, "beta_cc", "five shares' data")
    column_close(got, TABLE5, "beta_usd", "five shares' data")


@check("Nothing passed in is changed", category="quality", concept="stat.ols",
       feedback="Pivot and convert into new tables; never add columns to the caller's DataFrames or sort them in place.")
def no_mutation(s):
    s.expect_no_mutation("beta_table", _P5.copy(), _S5.copy(), FX.copy(), FUNDAMENTALS.copy(), INDEX.copy(), RF.copy())
