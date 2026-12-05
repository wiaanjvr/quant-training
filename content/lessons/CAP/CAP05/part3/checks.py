import json
import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

BOOK = json.load(open("cap05_book.json", encoding="utf-8"))
MARKET = json.load(open("cap05_market.json", encoding="utf-8"))
RETURNS = pd.read_csv("cap05_factor_returns.csv", index_col="date")
RECORD = pd.read_csv("cap05_backtest.csv", parse_dates=["date"]).set_index("date")


def ll(count, probability):
    return 0.0 if count == 0 else count * math.log(probability)


@check("The VaR record uses strict breaches and Kupiec coverage", concept="risk.var_backtesting",
       feedback="A breach is actual loss strictly greater than forecast VaR. Compute the unrestricted rate k/n and "
       "the unrestricted and null likelihoods with 0 log 0 defined as zero.")
def backtest(s):
    got = s.call("backtest_var", RECORD["actual_loss"], RECORD["forecast_var"], 0.99)
    flags = RECORD["actual_loss"].to_numpy() > RECORD["forecast_var"].to_numpy()
    n, k, p = len(flags), int(flags.sum()), 0.01
    lr = -2 * ((ll(n-k, 1-p) + ll(k, p)) - (ll(n-k, 1-k/n) + ll(k, k/n)))
    keys = {"days", "breaches", "breach_rate", "expected_breaches", "kupiec_lr", "kupiec_p",
            "independence_lr", "independence_p", "mean_breach_loss", "breach_dates"}
    expect.true(set(got) == keys, f"`backtest_var` should contain {sorted(keys)}; got {short(got)}.")
    expect.equal(got["days"], 250, what='backtest["days"]')
    expect.equal(got["breaches"], 9, what='backtest["breaches"]')
    expect.close(got["kupiec_lr"], lr, rel=1e-12, what="Kupiec likelihood ratio")
    expect.close(got["kupiec_p"], stats.chi2.sf(lr, 1), rel=1e-12, what="Kupiec p-value")
    expect.close(got["mean_breach_loss"], float(RECORD["actual_loss"][flags].mean()), rel=1e-12,
                 what="the mean loss on breaches")
    expect.equal(got["breach_dates"], [str(x.date()) for x in RECORD.index[flags]], what="the breach dates")


@check("Christoffersen independence sees clustering, including endpoint counts", concept="risk.var_backtesting",
       feedback="Use transitions between consecutive flags. The restricted probability is the overall transition into a "
       "breach; the unrestricted probabilities are P(1|0) and P(1|1), each with zero-denominator fallbacks.")
def independence(s):
    flags = np.array([0, 0, 1, 1, 0, 0, 0, 1, 0], dtype=int)
    got = s.call("backtest_var", pd.Series(flags, dtype=float), pd.Series(np.zeros_like(flags)), 0.99)
    # Ones are breaches because actual is 1 and forecast is zero; the test then follows the known transition counts.
    a, b = flags[:-1], flags[1:]
    n00, n01 = int((~a.astype(bool) & ~b.astype(bool)).sum()), int((~a.astype(bool) & b.astype(bool)).sum())
    n10, n11 = int((a.astype(bool) & ~b.astype(bool)).sum()), int((a.astype(bool) & b.astype(bool)).sum())
    pi = (n01 + n11) / (len(flags) - 1)
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    restricted = ll(n00+n10, 1-pi) + ll(n01+n11, pi)
    free = ll(n00, 1-pi01) + ll(n01, pi01) + ll(n10, 1-pi11) + ll(n11, pi11)
    lr = -2 * (restricted - free)
    expect.close(got["independence_lr"], lr, rel=1e-10, tol=1e-12, what="independence likelihood ratio")


@check("Backtest edge counts return defined statistics, not NaN from a log", category="edge",
       concept="risk.var_backtesting", feedback="Define 0 log 0 as zero and reject lengths that do not match. A sequence "
       "with no breaches or every day in breach is still a record.")
def backtest_edges(s):
    for losses in (np.zeros(20), np.ones(20)):
        got = s.call("backtest_var", losses, np.full(20, 0.5), 0.99)
        expect.true(math.isfinite(got["kupiec_p"]) and 0 <= got["kupiec_p"] <= 1, "Kupiec p is not finite.")
        expect.true(math.isfinite(got["independence_p"]) and 0 <= got["independence_p"] <= 1,
                    "Independence p is not finite.")
    tied = s.call("backtest_var", [0.5], [0.5], 0.99)
    expect.equal(tied["breaches"], 0, what="a loss exactly equal to its forecast")
    expect.raises(ValueError, s.fn("backtest_var"), [0.1], [0.1, 0.2], 0.99)
    expect.raises(
        ValueError,
        s.fn("backtest_var"),
        pd.Series([0.1], index=pd.to_datetime(["2030-01-01"])),
        pd.Series([0.2], index=pd.to_datetime(["2030-01-02"])),
        0.99,
    )


@check("Holding, factor and category contributions reconcile to total volatility", category="numerical",
       concept="risk.risk_decomposition", feedback="Use Euler marginal contributions: holding loading rows times Sigma "
       "times total loading, divided by sigma. Factor components transpose the same calculation.")
def decomposition(s):
    priced = s.call("price_book", BOOK, MARKET)
    robust = s.call("robust_covariance", RETURNS)
    got = s.call("risk_decomposition", priced, robust["covariance"])
    factors = list(robust["covariance"].columns)
    B = priced[factors].to_numpy(dtype=float)
    cov = robust["covariance"].to_numpy(dtype=float)
    beta = B.sum(axis=0)
    sigma = float(math.sqrt(beta @ cov @ beta))
    holding = (B @ (cov @ beta)) / sigma
    factor = beta * (cov @ beta) / sigma
    expect.close(got["volatility"], sigma, rel=1e-12, what="daily portfolio volatility")
    for key in ("holding", "factor", "currency", "asset_class"):
        component = got[key]["component"]
        expect.close(float(component.sum()), sigma, rel=1e-12, tol=1e-7, what=f"{key} contributions")
        expect.close(float(got[key]["share"].sum()), 1.0, rel=1e-10, what=f"{key} component shares")
    expect.close(float(got["holding"]["component"].sum()), float(holding.sum()), rel=1e-12,
                 what="the holding components")
    expect.close(float(got["factor"]["component"].sum()), float(factor.sum()), rel=1e-12,
                 what="the factor components")


@check("Concentration is gross and the thinnest instrument takes 30 days", concept="risk.concentration",
       feedback="Concentration weights divide the absolute marked value by the gross total. Apply the 20% participation "
       "rate to quantity / average daily volume for shares, and the named fixture horizon for the other instruments.")
def concentration(s):
    priced = s.call("price_book", BOOK, MARKET)
    got = s.call("concentration_liquidity", priced, BOOK, MARKET, 0.20)
    values = priced["value_base"].abs()
    weights = values / values.sum()
    hhi = float((weights ** 2).sum())
    expect.close(got["hhi"], hhi, rel=1e-12, what="HHI")
    expect.close(got["effective_holdings"], 1 / hhi, rel=1e-12, what="effective holdings")
    expect.close(got["top1_share"], float(weights.max()), rel=1e-12, what="top-one share")
    expect.close(got["top3_share"], float(weights.nlargest(3).sum()), rel=1e-12, what="top-three share")
    expect.equal(int(got["liquidity"].at["WRW", "liquidity_days"]), 30, what="WRW liquidation days")
    expect.equal(int(got["liquidity"].at["VHB038", "liquidity_days"]), 20, what="VHB038 liquidation days")
    expect.close(float(got["liquidity"].at["WRW", "spread_cost"]), abs(values["WRW"]) * 0.0046, rel=1e-12,
                 what="WRW spread cost")


@check("Hidden check", hidden=True, category="correctness", concept="risk.marginal_contribution",
       feedback="A hidden two-factor book has signed loadings and a cross-covariance. Euler components can be negative, but "
       "holding, factor and category totals must still reconcile.")
def hidden_components(s):
    priced = pd.DataFrame({
        "asset_class": ["equity", "bond"], "currency": ["GBP", "USD"],
        "value_base": [500.0, 300.0], "equity": [400.0, -50.0], "rates": [0.0, -200.0],
    }, index=["A", "B"])
    cov = pd.DataFrame([[0.04, 0.01], [0.01, 0.02]], index=["equity", "rates"],
                       columns=["equity", "rates"])
    got = s.call("risk_decomposition", priced, cov)
    beta = np.array([350.0, -200.0])
    sigma = math.sqrt(beta @ cov.to_numpy() @ beta)
    expect.close(got["volatility"], sigma, rel=1e-12, what="hidden volatility")
    for key in ("holding", "factor", "currency", "asset_class"):
        expect.close(float(got[key]["component"].sum()), sigma, rel=1e-12, what=f"hidden {key} sum")


@check("Hidden check", hidden=True, category="edge", concept="risk.liquidity_horizon",
       feedback="Hidden liquidation data can have fractional participation and a quantity below ADV. Ceiling the day count, "
       "never round it down, and reject zero or negative participation.")
def hidden_liquidity(s):
    priced = pd.DataFrame({"kind": ["equity"], "asset_class": ["equity"], "currency": ["GBP"],
                           "value_base": [101.0]}, index=["X"])
    book = [{"instrument_id": "X", "kind": "equity", "ticker": "X", "quantity": 10.0, "currency": "GBP"}]
    market = {"average_daily_volume": {"X": 100.0}, "spread_bps": {"X": 8.0}}
    got = s.call("concentration_liquidity", priced, book, market, 0.10)
    expect.equal(int(got["liquidity"].at["X", "liquidity_days"]), 1, what="hidden one-day liquidity")
    expect.raises(ValueError, s.fn("concentration_liquidity"), priced, book, market, 0.0)


@check("Risk views do not change the marked book, record or covariance", category="quality",
       concept="se.reproducibility", feedback="All three functions should work from copies or aligned columns, preserving "
       "the caller's objects and their labels.")
def no_mutation(s):
    priced = s.call("price_book", BOOK, MARKET)
    cov = s.call("robust_covariance", RETURNS)["covariance"]
    s.expect_no_mutation("risk_decomposition", priced.copy(), cov.copy())
    s.expect_no_mutation("concentration_liquidity", priced.copy(), BOOK, MARKET, 0.20)
    s.expect_no_mutation("backtest_var", RECORD["actual_loss"].copy(), RECORD["forecast_var"].copy(), 0.99)
