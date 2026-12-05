import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
HOLD = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
KEYS = ("value", "returns_used", "volatility", "ewma_volatility", "var_99", "es_99", "var_95_month", "max_drawdown", "hhi",
        "top5_share", "currency_exposure", "contributions")
_rate = {(d, c): u for d, c, u in FX[["date", "currency", "usd_per_unit"]].itertuples(index=False)}


def rows(client):
    return HOLD[HOLD["client_id"] == client][["ticker", "quantity", "currency"]].reset_index(drop=True)


def reference(positions, prices, base):
    """Dictionaries and loops: quantities by ticker, each close times the same day's rates."""
    qty, ccy = {}, {}
    for t, q, c in positions.itertuples(index=False):
        qty[t] = qty.get(t, 0) + q
        ccy[t] = c
    p = prices.copy()
    p["date"] = pd.to_datetime(p["date"])
    close = {(d, t): x for d, t, x in p[["date", "ticker", "close"]].itertuples(index=False)}
    dates = sorted(p["date"].unique())
    usd = lambda d, c: 1.0 if c == "USD" else _rate[(d, c)]  # noqa: E731
    names = sorted(qty)
    L = np.array([[close[(d, t)] * usd(d, ccy[t]) / usd(d, base) for t in names] for d in dates])
    v = L[-1] * np.array([qty[t] for t in names])
    w = v / v.sum()
    A = L[1:] / L[:-1] - 1
    r = A @ w
    var2 = r[0] ** 2
    for x in r[1:]:
        var2 = 0.94 * var2 + 0.06 * x * x
    g = np.cumprod(np.r_[1.0, 1 + r])
    month = g[21:] / g[:-21] - 1
    q99 = np.quantile(r, 0.01)
    S = np.cov(A, rowvar=False)
    cur = {}
    for t, x in zip(names, w):
        cur[ccy[t]] = cur.get(ccy[t], 0.0) + x
    return {"value": v.sum(), "returns_used": len(r), "volatility": r.std(ddof=1) * math.sqrt(252),
            "ewma_volatility": math.sqrt(252 * var2), "var_99": -q99, "es_99": -r[r <= q99].mean(),
            "var_95_month": -np.quantile(month, 0.05), "max_drawdown": (g / np.maximum.accumulate(g) - 1).min(),
            "hhi": (w ** 2).sum(), "top5_share": np.sort(w)[-5:].sum(), "currency_exposure": cur,
            "contributions": dict(zip(names, w * (S @ w) / (w @ S @ w)))}


def agrees(s, positions, prices, base, label):
    got = s.call("risk_pack", positions, prices, FX, base)
    expect.true(isinstance(got, dict) and set(got) == set(KEYS),
                f"`risk_pack({label})` should return a dict with exactly the keys {', '.join(KEYS)}; it returned {short(got)}.")
    ref = reference(positions, prices, base)
    for k in KEYS:
        if k == "returns_used":
            expect.equal(int(got[k]), ref[k], what=f'risk_pack({label})["returns_used"]')
        elif k in ("currency_exposure", "contributions"):
            for name, value in ref[k].items():
                expect.close(float(got[k][name]), value, rel=1e-8, tol=1e-12, what=f'risk_pack({label})["{k}"][{name!r}]')
        else:
            expect.close(float(got[k]), float(ref[k]), rel=1e-8, what=f'risk_pack({label})["{k}"]')


def faulty_ewma(returns, lam=0.94):
    return np.sqrt(252 * returns.pow(2).ewm(alpha=1 - lam).mean())


def faulty_drawdown(returns):
    g = np.cumprod(1 + np.asarray(returns, dtype=float))
    return float(np.min(g / np.maximum.accumulate(g) - 1))


def faulty_es(returns, confidence):
    return float(-np.quantile(np.asarray(returns, dtype=float), 1 - confidence))


def faulty_portfolio(positions, prices, fx_rates, base):
    closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0).reindex(closes.index)
    names = sorted(set(positions["ticker"]))
    levels = closes[names] * in_base[[positions.set_index("ticker")["currency"].groupby(level=0).first()[n] for n in names]].to_numpy()
    qty = positions.groupby("ticker", sort=False)["quantity"].sum().to_numpy()
    values = levels.iloc[-1] * qty
    weights = values / values.sum()
    return levels.pct_change().iloc[1:] @ weights, weights, float(values.sum())


@check("Your tests pass on your engine", category="quality", concept="se.unit_tests",
       feedback="A test that fails on correct code asserts something that is not true; check the values you built by hand.")
def tests_pass(s):
    s.expect_tests_pass()


@check("Your tests catch an EWMA with adjust=True", category="quality", concept="risk.ewma",
       feedback="pandas' default ewm weights the early days differently from the firm's recursion. Two or three hand-made "
       "returns and the recursion written out show it.")
def catch_ewma(s):
    s.expect_tests_catch("ewma_volatility", faulty_ewma, "uses pandas' default adjust=True")


@check("Your tests catch a drawdown that forgets the starting 1", category="quality", concept="risk.max_drawdown",
       feedback="A loss on the very first day is already a drawdown from the starting value of 1 (C6 sheet, section 6).")
def catch_drawdown(s):
    s.expect_tests_catch("max_drawdown", faulty_drawdown, "starts the running peak at the first return instead of at 1")


@check("Your tests catch an ES that is only the VaR", category="quality", concept="risk.expected_shortfall",
       feedback="ES averages the tail beyond the VaR, so for any spread-out sample it is strictly larger.")
def catch_es(s):
    s.expect_tests_catch("expected_shortfall", faulty_es, "returns the VaR instead of the average beyond it")


@check("Your tests catch quantities matched by position", category="quality", concept="risk.concentration",
       feedback="Give positions in an order different from the price table's columns and assert the value or a weight.")
def catch_position(s):
    s.expect_tests_catch("portfolio_returns", faulty_portfolio, "matches quantities to prices by position, not by ticker")


@check("The Abiodun Family's pack", concept="risk.historical_var",
       feedback="Every figure from one table of base-currency returns on every date, today's weights held constant: the C6 "
       "sheet's sections 3, 5, 6, 7 and 15.")
def abiodun(s):
    agrees(s, rows("C030"), PRICES, "USD", "abiodun_rows, prices, fx_rates, 'USD'")


@check("The EWMA uses nothing from the future", category="edge", concept="risk.ewma",
       feedback="An estimate dated t uses returns up to and including t (C6 sheet, section 5): no centred windows, no "
       "statistics of the whole series.")
def no_lookahead(s):
    r = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().iloc[1:]
    s.expect_no_lookahead("ewma_volatility", r)


@check("Nothing it is given changes", category="quality", concept="risk.currency_exposure",
       feedback="Group, pivot and convert copies; the positions, prices and rates must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("risk_pack", rows("C030"), PRICES.copy(), FX.copy(), "USD")


@check("Hidden check", hidden=True, category="correctness", concept="risk.risk_decomposition",
       feedback="A hidden client in another base currency, from raw custodian rows, on a price history with extra columns "
       "that never happened: your pack differs from the reference. Nothing may assume dollars, the firm's own prices or a "
       "price table with only date, ticker and close.")
def other_client(s):
    agrees(s, rows("C018"), PRICES, "EUR", "a hidden euro client")
    env = pd.read_parquet("high_volatility_prices.parquet")
    agrees(s, rows("C010"), env, "GBP", "a hidden sterling client in another market")
