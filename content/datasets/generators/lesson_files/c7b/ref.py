"""Reference options and hedging library for C7.6 to C7.10, C7.P1 and C7.B1 (module C7, second author).

Written independently of the player-facing solutions and used for every figure in the prose, every question key
and every purpose-built file. Run from the repository root with the sandbox interpreter:

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/c7b/ref.py

It extends the C7.1 to C7.5 definitions sheet (c7a/ref.py, imported here as `c7a`), whose bond, curve, credit and
forward conventions are unchanged. Conventions fixed for the second half of the module:

  * Option time. T = calendar days / 365 (ACT/365), as C7.5's `continuous_rate`. An option expiring on the
    same day of the month two years later from 10 August 2026 has T = 731 / 365.
  * Rates. r is the continuously compounded zero rate at T on the option currency's government curve, built by
    C7.3 (c7a.bootstrap, log-linear discount factors): r = -ln DF(T) / T. Income q (a dividend yield, or for a
    currency the base currency's rate) is continuously compounded, as C7.5's `income`. Halcyon Data pays no
    dividend; the v1 universe index is modelled with q = 0 because v1 prices model no ex-dividend drop.
  * Historical volatility. Sample standard deviation (ddof=1) of the last 252 daily log returns,
    log_return = ln(P_t / P_{t-1}), times sqrt(252): a trading-day volatility applied to calendar-day T, the
    firm's convention (the v1 calendar has about 261 business days a year, so this understates the variance per
    calendar year by about 3.5%; lessons say so where it matters).
  * Black-Scholes-Merton. d1 = [ln(S/K) + (r - q + vol^2/2) T] / (vol sqrt T), d2 = d1 - vol sqrt T;
    call = S e^{-qT} N(d1) - K e^{-rT} N(d2); put = K e^{-rT} N(-d2) - S e^{-qT} N(-d1).
  * Greeks, stored per unit, never per day or per vol point (those are presentation only):
    delta = dV/dS; gamma = d2V/dS2; vega = dV/dvol per 1.00 of vol (divide by 100 for one vol point);
    theta = dV/dt per year of calendar time passing (= -dV/dT; divide by 365 for a day); rho = dV/dr per 1.00 of
    rate (divide by 10,000 for a basis point).
  * Binomial tree. Cox-Ross-Rubinstein: dt = T / n, u = e^{vol sqrt dt}, d = 1 / u,
    p = (e^{(r - q) dt} - d) / (u - d), discounting e^{-r dt} per step; American exercise compares with intrinsic
    value at every node. Checks compare trees with Black-Scholes within an O(1/n) tolerance, never node by node.
  * Monte Carlo. S_T = S exp((r - q - vol^2/2) T + vol sqrt T Z), Z standard normal from the `rng` passed in;
    price = e^{-rT} mean(payoff), standard error = e^{-rT} std(payoff, ddof=1) / sqrt(n).
  * Implied volatility. Root of BS(vol) - price on [1e-6, 5] by brentq. A price on or outside the no-arbitrage
    bounds raises ValueError: call in (max(S e^{-qT} - K e^{-rT}, 0), S e^{-qT}), put in
    (max(K e^{-rT} - S e^{-qT}, 0), K e^{-rT}).
  * Hedging time. Each row of a path carries its own time in years; on real data t = calendar days / 365 from the
    first row, so a Friday-to-Monday step is 3 / 365. Simulated paths use equal steps of T / steps.
  * Discrete delta hedge of a short option (C7.10): at t_0 sell the option at BS(vol) and buy delta shares, the
    rest in cash; at each rebalancing time the cash first grows by e^{r (t_i - t_{i-1})} (also between
    rebalancing times), then shares are traded to the new delta; at expiry the shares are sold, the payoff is paid.
    The hedging error is the final cash. Share income q accrues to the shares held (q = 0 in every lesson file).
  * EUR/GBP. The cross rate is usd_per_unit(EUR) / usd_per_unit(GBP) pounds per euro on the same date; forwards by
    C7.5's covered interest parity: GBP (quote) ACT/365, EUR (base) ACT/360.
"""
from __future__ import annotations

import importlib.util
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

_spec = importlib.util.spec_from_file_location("c7a_ref", Path(__file__).resolve().parent.parent / "c7a" / "ref.py")
c7a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c7a)

ROOT = "content/datasets/v1"


# ---------------------------------------------------------------- dates, rates, data
def year_fraction(start: str, end: str) -> float:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days / 365


def zero_rate(currency: str, day: str, years: float) -> float:
    ts, dfs = c7a.curve_for(currency, day)
    return float(-np.log(c7a.discount(ts, dfs, years)) / years)


def closes(ticker: str) -> pd.Series:
    p = pd.read_csv(f"{ROOT}/market/prices.csv")
    return p[p.ticker == ticker].set_index("date")["close"]


def index_levels() -> pd.Series:
    return pd.read_csv(f"{ROOT}/market/index.csv").set_index("date")["level"]


def hist_vol(series: pd.Series, end: str, window: int = 252) -> float:
    lr = np.log(series.loc[:end]).diff().dropna().iloc[-window:]
    return float(lr.std(ddof=1) * math.sqrt(252))


def gbp_per_eur(day: str) -> float:
    fx = pd.read_csv(f"{ROOT}/market/fx_rates.csv")
    d = fx[fx.date == day].set_index("currency")["usd_per_unit"]
    return float(d["EUR"] / d["GBP"])


# ---------------------------------------------------------------- Black-Scholes and Greeks
def d1d2(S, K, T, r, vol, q=0.0):
    sd = vol * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * vol * vol) * T) / sd
    return d1, d1 - sd


def bs(kind, S, K, T, r, vol, q=0.0):
    d1, d2 = d1d2(S, K, T, r, vol, q)
    if kind == "call":
        return S * math.exp(-q * T) * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    if kind == "put":
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * math.exp(-q * T) * norm.cdf(-d1)
    raise ValueError(kind)


def greeks(kind, S, K, T, r, vol, q=0.0):
    d1, d2 = d1d2(S, K, T, r, vol, q)
    eq, er, sq = math.exp(-q * T), math.exp(-r * T), math.sqrt(T)
    gamma = eq * norm.pdf(d1) / (S * vol * sq)
    vega = S * eq * norm.pdf(d1) * sq
    common = -S * eq * norm.pdf(d1) * vol / (2 * sq)
    if kind == "call":
        delta = eq * norm.cdf(d1)
        theta = common - r * K * er * norm.cdf(d2) + q * S * eq * norm.cdf(d1)
        rho = K * T * er * norm.cdf(d2)
    else:
        delta = -eq * norm.cdf(-d1)
        theta = common + r * K * er * norm.cdf(-d2) - q * S * eq * norm.cdf(-d1)
        rho = -K * T * er * norm.cdf(-d2)
    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}


def crr(kind, S, K, T, r, vol, n, q=0.0, american=False):
    dt = T / n
    u = math.exp(vol * math.sqrt(dt))
    d = 1 / u
    p = (math.exp((r - q) * dt) - d) / (u - d)
    disc = math.exp(-r * dt)
    j = np.arange(n + 1)
    s = S * u ** (n - j) * d ** j
    pay = (lambda x: np.maximum(x - K, 0.0)) if kind == "call" else (lambda x: np.maximum(K - x, 0.0))
    v = pay(s)
    for step in range(n - 1, -1, -1):
        v = disc * (p * v[:-1] + (1 - p) * v[1:])
        if american:
            s = S * u ** (step - np.arange(step + 1)) * d ** np.arange(step + 1)
            v = np.maximum(v, pay(s))
    return float(v[0])


def mc(kind, S, K, T, r, vol, n, rng, q=0.0):
    z = rng.standard_normal(n)
    st = S * np.exp((r - q - 0.5 * vol * vol) * T + vol * math.sqrt(T) * z)
    pay = np.maximum(st - K, 0.0) if kind == "call" else np.maximum(K - st, 0.0)
    disc = math.exp(-r * T)
    return float(disc * pay.mean()), float(disc * pay.std(ddof=1) / math.sqrt(n))


def payoff_moments(kind, S, K, T, r, vol, q=0.0):
    """Exact mean and standard deviation of the discounted payoff under the risk-neutral lognormal law."""
    m = bs(kind, S, K, T, r, vol, q)  # e^{-rT} E[payoff]
    F = S * math.exp((r - q) * T)
    sd = vol * math.sqrt(T)
    # E[S_T^2 1{S_T > K}] etc. with ln S_T ~ N(ln F - sd^2/2, sd^2)
    mu = math.log(F) - 0.5 * sd * sd
    a = (math.log(K) - mu) / sd  # standardised log strike
    e_s2_above = math.exp(2 * mu + 2 * sd * sd) * norm.sf(a - 2 * sd)
    e_s_above = math.exp(mu + 0.5 * sd * sd) * norm.sf(a - sd)
    p_above = norm.sf(a)
    if kind == "call":
        second = e_s2_above - 2 * K * e_s_above + K * K * p_above
    else:
        e_s2_below = math.exp(2 * mu + 2 * sd * sd) * norm.cdf(a - 2 * sd)
        e_s_below = math.exp(mu + 0.5 * sd * sd) * norm.cdf(a - sd)
        second = K * K * norm.cdf(a) - 2 * K * e_s_below + e_s2_below
    disc = math.exp(-r * T)
    var = disc * disc * second - m * m
    return m, math.sqrt(max(var, 0.0))


# ---------------------------------------------------------------- implied volatility
def bounds(kind, S, K, T, r, q=0.0):
    fs, fk = S * math.exp(-q * T), K * math.exp(-r * T)
    return (max(fs - fk, 0.0), fs) if kind == "call" else (max(fk - fs, 0.0), fk)


def implied_vol(price, kind, S, K, T, r, q=0.0):
    lo, hi = bounds(kind, S, K, T, r, q)
    if not lo < price < hi:
        raise ValueError("price outside the no-arbitrage bounds")
    return brentq(lambda v: bs(kind, S, K, T, r, v, q) - price, 1e-6, 5.0, xtol=1e-14, rtol=1e-14, maxiter=500)


# ---------------------------------------------------------------- hedging
def gbm_paths(S, T, mu, vol, steps, n, rng):
    dt = T / steps
    z = rng.standard_normal((n, steps))
    logs = np.cumsum((mu - 0.5 * vol * vol) * dt + vol * math.sqrt(dt) * z, axis=1)
    return S * np.exp(np.hstack([np.zeros((n, 1)), logs]))


def hedge_short(times, spots, kind, K, r, vol, every=1, q=0.0):
    """Hedging error of a short option sold at BS(vol) and delta-hedged at every `every`-th row (and the first).
    times[0] = 0, expiry = times[-1]. Returns the final cash after paying the payoff."""
    times = np.asarray(times, float)
    spots = np.asarray(spots, float)
    T = times[-1]
    price = bs(kind, spots[0], K, T, r, vol, q)
    held = greeks(kind, spots[0], K, T, r, vol, q)["delta"]
    cash = price - held * spots[0]
    for i in range(1, len(times)):
        dt = times[i] - times[i - 1]
        cash = cash * math.exp(r * dt) + held * spots[i - 1] * (math.exp(q * dt) - 1)  # income on shares held
        if i == len(times) - 1:
            break
        if i % every == 0:
            new = greeks(kind, spots[i], K, T - times[i], r, vol, q)["delta"]
            cash -= (new - held) * spots[i]
            held = new
    pay = max(spots[-1] - K, 0.0) if kind == "call" else max(K - spots[-1], 0.0)
    return cash + held * spots[-1] - pay


if __name__ == "__main__":
    S, K, T, r, v = 38.07, 32.0, 731 / 365, zero_rate("EUR", "2026-08-10", 731 / 365), hist_vol(closes("HLD"), "2026-08-10")
    print("HLD 10 Aug 2026", S, "r", round(r, 6), "vol", round(v, 5))
    for kind in ("put", "call"):
        print(kind, round(bs(kind, S, K, T, r, v), 4), {k: round(x, 5) for k, x in greeks(kind, S, K, T, r, v).items()},
              "crr500", round(crr(kind, S, K, T, r, v, 500), 4))
    print("mc", mc("put", S, K, T, r, v, 100_000, np.random.default_rng(20261201)), payoff_moments("put", S, K, T, r, v))
