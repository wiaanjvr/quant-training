import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv")
CURVES = pd.read_csv("yield_curves.csv")
BANK = pd.read_csv("bank_quotes.csv").set_index("strike")
FIELDS = {"vol": "number", "rate": "number", "put": "number", "call": "number", "transfer": "number", "bank_transfer": "number"}
GRID_T = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}


def ref_vol(ticker, date, window=252):
    wide = PRICES.pivot(index="date", columns="ticker", values="close")[ticker].loc[:date]
    r = np.diff(np.log(wide.to_numpy()))[-window:]
    return float(np.sqrt(np.sum((r - r.mean()) ** 2) / (len(r) - 1)) * math.sqrt(252))


def ref_zero(currency, date, years):
    """C7.3's curve, rebuilt independently: par yields linear in maturity, bootstrapped, log-linear discount factors."""
    q = CURVES[(CURVES.currency == currency) & (CURVES.date == date)].set_index("tenor")["yield"]
    f = 1 if currency == "EUR" else 2
    basis = 360 if currency in ("USD", "EUR") else 365
    known = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    xs, ys = [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    coupon_dates = [k / f for k in range(1, 30 * f + 1)]
    for i, T in enumerate(coupon_dates):
        if T < 1:
            continue
        c = np.interp(T, xs, ys) / f
        known[T] = (1 - c * sum(known[u] for u in coupon_dates[:i])) / (1 + c)
    ts = np.array([0.0] + sorted(known))
    ls = np.log(np.array([1.0] + [known[t] for t in sorted(known)]))
    if years <= ts[-1]:
        log_df = np.interp(years, ts, ls)
    else:
        log_df = ls[-1] + (ls[-1] - ls[-2]) / (ts[-1] - ts[-2]) * (years - ts[-1])
    return float(-log_df / years)


def bs(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def ref_legs(ticker, currency, date, expiry, legs):
    S = float(PRICES[(PRICES.ticker == ticker) & (PRICES.date == date)].close.iloc[0])
    T = (pd.Timestamp(expiry) - pd.Timestamp(date)).days / 365
    v, r = ref_vol(ticker, date), ref_zero(currency, date, T)
    return [bs(k, S, K, T, r, v) for k, K in legs]


@check("Halcyon's historical volatility on the valuation date", concept="deriv.black_scholes",
       feedback="Log returns ln(close_t / close_{t-1}) of the ticker alone, sorted by date, up to and including the date; the "
       "last 252 of them; their sample standard deviation (ddof=1) times sqrt(252).")
def vol(s):
    expect.close(s.call("historical_vol", PRICES, "HLD", "2026-08-10"), ref_vol("HLD", "2026-08-10"), kind="numerical",
                 what="historical_vol(prices, 'HLD', '2026-08-10')")
    expect.close(s.call("historical_vol", PRICES, "QLN", "2026-10-30", 60), ref_vol("QLN", "2026-10-30", 60), kind="numerical",
                 what="historical_vol(prices, 'QLN', '2026-10-30', 60)")


@check("Nothing after the valuation date changes the volatility", category="edge", concept="deriv.black_scholes",
       feedback="On 10 August the firm knew only closes up to 10 August. Filter by date before taking the last 252 returns, "
       "so that later rows in the file cannot move the answer.")
def no_lookahead(s):
    cut = PRICES[PRICES["date"] <= "2026-03-31"]
    expect.close(s.call("historical_vol", PRICES, "HLD", "2026-03-31"), s.call("historical_vol", cut, "HLD", "2026-03-31"),
                 tol=1e-12, what="historical_vol(all prices, 'HLD', '2026-03-31') against the prices cut at that date")


@check("The zero rate to expiry, off C7.3's curve", concept="fi.spot_forward_rates",
       feedback="Build the curve from that currency's seven quotes on that date with C7.3's bootstrap_curve, take the "
       "log-linear discount factor at `years` and convert: -ln P / years, a continuously compounded rate.")
def rate(s):
    for currency, date, years in (("EUR", "2026-08-10", 731 / 365), ("USD", "2026-10-30", 364 / 365), ("GBP", "2025-10-30", 3.7)):
        expect.close(s.call("zero_rate", CURVES, currency, date, years), ref_zero(currency, date, years), kind="rate", tol=1e-9,
                     what=f"zero_rate(curves, '{currency}', '{date}', {years:.4f})")


@check("Each leg valued from that day's data", concept="deriv.black_scholes",
       feedback="Spot is that day's close; years are calendar days to expiry over 365; the volatility and the zero rate are "
       "your two functions' on that date; no income. Return the values in the order of the legs.")
def legs(s):
    for ticker, currency, date, expiry, lg in (("HLD", "EUR", "2026-08-10", "2028-08-10", [("put", 32.0), ("call", 48.0)]),
                                               ("VRC", "USD", "2026-03-31", "2027-03-31", [("call", 80.0), ("put", 60.0), ("put", 70.33)])):
        got = s.call("leg_values", PRICES, CURVES, ticker, currency, date, expiry, lg)
        expect.seq_close(list(got), ref_legs(ticker, currency, date, expiry, lg), tol=1e-7,
                         what=f"leg_values(prices, curves, '{ticker}', '{currency}', '{date}', '{expiry}', {lg})")


@check("FINDINGS: the collar at the firm's values and at the bank's", concept="deriv.risk_neutral",
       feedback="put and call are your leg values per share; transfer = 1,500,000 x (call - put) at your values; "
       "bank_transfer the same with the bank's 48 call and 32 put.")
def findings(s):
    found = s.findings(FIELDS)
    p, c = ref_legs("HLD", "EUR", "2026-08-10", "2028-08-10", [("put", 32.0), ("call", 48.0)])
    expect.close(found["vol"], ref_vol("HLD", "2026-08-10"), kind="numerical", what='FINDINGS["vol"]')
    expect.close(found["rate"], ref_zero("EUR", "2026-08-10", 731 / 365), kind="rate", what='FINDINGS["rate"]')
    expect.close(found["put"], p, tol=1e-6, what='FINDINGS["put"]')
    expect.close(found["call"], c, tol=1e-6, what='FINDINGS["call"]')
    expect.close(found["transfer"], 1_500_000 * (c - p), tol=1.0, what='FINDINGS["transfer"]')
    expect.close(found["bank_transfer"], 1_500_000 * (BANK.loc[48.0, "call"] - BANK.loc[32.0, "put"]), tol=0.01,
                 what='FINDINGS["bank_transfer"]')


@check("The tables you are given are not changed", category="edge", concept="deriv.black_scholes",
       feedback="Filter and sort into new objects; never sort the prices in place or add columns to them.")
def untouched(s):
    small = PRICES[PRICES["ticker"].isin(["HLD", "VRC"])].copy()
    s.expect_no_mutation("historical_vol", small, "HLD", "2026-08-10")


@check("The legs at another volatility estimate's date", category="edge", concept="deriv.risk_neutral",
       feedback="leg_values must take its volatility and rate from the date it is given: a call and a put with one strike on "
       "the same date must still satisfy parity with that date's spot and rate.")
def parity_on_date(s):
    got = s.call("leg_values", PRICES, CURVES, "HLD", "EUR", "2026-06-15", "2027-06-15", [("call", 40.0), ("put", 40.0)])
    S = float(PRICES[(PRICES.ticker == "HLD") & (PRICES.date == "2026-06-15")].close.iloc[0])
    r = ref_zero("EUR", "2026-06-15", 1.0)
    expect.close(got[0] - got[1], S - 40.0 * math.exp(-r), tol=1e-7, what="call less put from leg_values on 15 June 2026")
