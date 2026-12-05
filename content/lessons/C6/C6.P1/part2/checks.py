import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
USD = FX.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
HOLD = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
MARKET = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
LIB = {"bear": ("2023-11-08", "2026-02-10"), "high_volatility": ("2024-03-25", "2024-09-25"),
       "regime_change": ("2025-05-15", "2026-07-16"), "rate_shock": ("2024-08-21", "2025-01-08"),
       "liquidity_crisis": ("2024-10-30", "2024-12-23")}
HIST = {n: pd.read_parquet(f"{n}_prices.parquet") for n in LIB}


def rows(client):
    return HOLD[HOLD["client_id"] == client][["ticker", "quantity", "currency"]].reset_index(drop=True)


def weights(positions, base):
    q = positions.groupby("ticker")["quantity"].sum()
    c = positions.groupby("ticker")["currency"].first()
    last = PRICES[PRICES["date"] == PRICES["date"].max()].set_index("ticker")["close"]
    v = {t: q[t] * last[t] * USD.iloc[-1][c[t]] / USD.iloc[-1][base] for t in q.index}
    total = sum(v.values())
    return {t: x / total for t, x in v.items()}, c


def port(positions, base):
    w, c = weights(positions, base)
    closes = PRICES.pivot(index="date", columns="ticker", values="close")
    lv = pd.DataFrame({t: closes[t] * USD[c[t]] / USD[base] for t in w})
    return (lv.pct_change().iloc[1:] * pd.Series(w)).sum(axis=1)


def ll(k, p):
    return k * math.log(p) if k > 0 else 0.0


def ref_backtest(r, c, window):
    x = r.to_numpy()
    f = np.array([-np.quantile(x[t - window:t], 1 - c) for t in range(window, len(x))])
    e = x[window:] < -f
    n, k, p = len(e), int(e.sum()), 1 - c
    lr = -2 * (ll(n - k, 1 - p) + ll(k, p) - ll(n - k, 1 - k / n) - ll(k, k / n))
    t = list(zip(e[:-1], e[1:]))
    n00, n01, n10, n11 = (sum(1 for a, b in t if (a, b) == pair) for pair in ((0, 0), (0, 1), (1, 0), (1, 1)))
    pi, p01 = (n01 + n11) / (n - 1), n01 / (n00 + n01)
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    ind = -2 * (ll(n00 + n10, 1 - pi) + ll(n01 + n11, pi) - ll(n00, 1 - p01) - ll(n01, p01) - ll(n10, 1 - p11) - ll(n11, p11))
    return f, k, stats.chi2.sf(lr, 1), stats.chi2.sf(ind, 1)


def ref_scen(positions, base, name):
    w, c = weights(positions, base)
    a, b = (pd.Timestamp(d) for d in LIB[name])
    h = HIST[name].copy()
    h["date"] = pd.to_datetime(h["date"])
    pa, pb = h[h["date"] == a].set_index("ticker")["close"], h[h["date"] == b].set_index("ticker")["close"]
    return sum(w[t] * ((pb[t] / pa[t]) * (USD.at[b, c[t]] / USD.at[b, base]) / (USD.at[a, c[t]] / USD.at[a, base]) - 1) for t in w)


def ref_beta(t):
    closes = PRICES.pivot(index="date", columns="ticker", values="close")
    d = pd.concat([MARKET, closes[t].pct_change()], axis=1).dropna().to_numpy()
    return np.polyfit(d[:, 0], d[:, 1], 1)[0]


def check_backtest(s, r, c, window, label):
    got = s.call("var_backtest", r, c, window)
    expect.true(isinstance(got, dict) and {"forecasts", "exceedances", "kupiec_p", "independence_p"} <= set(got),
                f"`var_backtest({label})` should return a dict with forecasts, exceedances, kupiec_p and independence_p; it returned {short(got)}.")
    f, k, kp, ip = ref_backtest(r, c, window)
    expect.true(isinstance(got["forecasts"], pd.Series) and got["forecasts"].index.equals(r.index[window:]),
                f'`var_backtest({label})["forecasts"]` should be a Series dated from the {window + 1}th return on.')
    expect.seq_close(list(got["forecasts"].iloc[[0, 100, -1]]), list(f[[0, 100, -1]]), tol=1e-12, what=f'var_backtest({label})["forecasts"]')
    expect.equal(int(got["exceedances"]), k, what=f'var_backtest({label})["exceedances"]')
    expect.close(float(got["kupiec_p"]), kp, rel=1e-8, tol=1e-12, what=f'var_backtest({label})["kupiec_p"]')
    expect.close(float(got["independence_p"]), ip, rel=1e-8, tol=1e-12, what=f'var_backtest({label})["independence_p"]')


@check("The Abiodun Family's record at 99%", concept="risk.var_backtesting",
       feedback="Forecast for day t: minus the 1% quantile of the 250 returns before t. An exceedance is a return below "
       "minus its forecast. Kupiec on (days, exceedances), Christoffersen on the sequence (the C6 sheet, section 9).")
def record(s):
    check_backtest(s, port(rows("C030"), "USD"), 0.99, 250, "abiodun_returns")


@check("No forecast uses its own day or a later one", category="edge", concept="risk.var_backtesting",
       feedback="Cut the returns short and the forecasts for the days that remain must not change: a forecast for day t "
       "may use only the returns before t.")
def no_lookahead(s):
    r = port(rows("C030"), "USD")
    full = s.call("var_backtest", r, 0.95, 120)["forecasts"]
    short_ = s.call("var_backtest", r.iloc[:400], 0.95, 120)["forecasts"]
    expect.seq_close(list(short_.to_numpy()), list(full.loc[short_.index].to_numpy()), tol=1e-15,
                     what="the forecasts on a shortened history against the full one")


@check("Hidden check", hidden=True, category="edge", concept="risk.var_backtesting",
       feedback="A return exactly at its forecast is not an exceedance: the failure test is strict, a return must be below "
       "minus the VaR.")
def boundary(s):
    r = pd.Series(np.zeros(15), index=pd.bdate_range("2026-01-05", periods=15))
    got = s.call("var_backtest", r, 0.99, 10)
    expect.equal(int(got["exceedances"]), 0, what="var_backtest(a return exactly at its forecast)['exceedances']")


@check("The crisis library on the family's holdings", concept="risk.historical_scenarios",
       feedback="Each window's two closes for every holding, compounded with its currency's move against the base between "
       "the same two dates, weighted by today's weights.")
def scenarios(s):
    got = s.call("scenario_pack", rows("C030"), PRICES, FX, "USD", HIST)
    expect.true(isinstance(got, dict) and set(got) == set(LIB), f"`scenario_pack(...)` should return a dict keyed by the five names; it returned {short(got)}.")
    for name in LIB:
        expect.close(float(got[name]), ref_scen(rows("C030"), "USD", name), rel=1e-9, what=f'scenario_pack(...)["{name}"]')


@check("Sensitivities and a designed scenario", concept="risk.sensitivity_analysis",
       feedback="Betas are OLS slopes of each share's local daily return on the market's. The market line is the weighted "
       "sum of betas x 0.01; each currency's, its weight x 0.01. The scenario reprices each share: (1 + beta m)(1 + x) - 1.")
def sensitivity(s):
    w, c = weights(rows("C030"), "USD")
    beta = {t: ref_beta(t) for t in w}
    got = s.call("sensitivities", rows("C030"), PRICES, FX, "USD", MARKET)
    expect.close(float(got["market"]), sum(w[t] * beta[t] for t in w) * 0.01, rel=1e-8, what='sensitivities(...)["market"]')
    expect.close(float(got["currencies"]["GBP"]), sum(w[t] for t in w if c[t] == "GBP") * 0.01, rel=1e-9, what='sensitivities(...)["currencies"]["GBP"]')
    got = s.call("hypothetical", rows("C030"), PRICES, FX, "USD", MARKET, -0.30, {"GBP": -0.10})
    expected = sum(w[t] * ((1 - 0.30 * beta[t]) * (0.90 if c[t] == "GBP" else 1.0) - 1) for t in w)
    expect.close(float(got), expected, rel=1e-8, what="hypothetical(..., -0.30, {'GBP': -0.10})")


@check("Nothing it is given changes", category="quality", concept="risk.currency_exposure",
       feedback="Pivot and compute on copies; the positions, prices, rates, histories and market must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("scenario_pack", rows("C030"), PRICES.copy(), FX.copy(), "USD", {"bear": HIST["bear"].copy()})
    s.expect_no_mutation("sensitivities", rows("C030"), PRICES.copy(), FX.copy(), "USD", MARKET.copy())


@check("Hidden check", hidden=True, category="correctness", concept="risk.hypothetical_scenarios",
       feedback="A hidden client in another base currency, with holdings in two foreign currencies, a backtest at another "
       "confidence and window, and a scenario moving only one of its currencies: your figures differ from the reference.")
def other_client(s):
    r = port(rows("C007"), "GBP")
    check_backtest(s, r, 0.95, 100, "a hidden client's returns, 0.95, 100")
    got = s.call("scenario_pack", rows("C007"), PRICES, FX, "GBP", {"rate_shock": HIST["rate_shock"]})
    expect.close(float(got["rate_shock"]), ref_scen(rows("C007"), "GBP", "rate_shock"), rel=1e-9, what="a hidden replay")
    w, c = weights(rows("C007"), "GBP")
    beta = {t: ref_beta(t) for t in w}
    got = s.call("hypothetical", rows("C007"), PRICES, FX, "GBP", MARKET, 0.10, {"EUR": 0.05})
    expected = sum(w[t] * ((1 + 0.10 * beta[t]) * (1.05 if c[t] == "EUR" else 1.0) - 1) for t in w)
    expect.close(float(got), expected, rel=1e-8, what="a hidden designed scenario")
