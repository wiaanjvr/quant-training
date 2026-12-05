import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv")
CURVES = pd.read_csv("yield_curves.csv")
KEYS = ["spot", "years", "rate", "vol", "value", "delta", "gamma", "vega", "theta", "rho"]
TERMS = ["delta", "gamma", "vega", "theta", "rho", "actual", "residual", "shares_alone"]


def vol(date):
    s = PRICES.pivot(index="date", columns="ticker", values="close")["HLD"].loc[:date].to_numpy()
    r = np.diff(np.log(s))[-252:]
    return float(r.std(ddof=1) * math.sqrt(252))


def zero(date, years):
    q = CURVES[(CURVES.currency == "EUR") & (CURVES.date == date)].set_index("tenor")["yield"]
    known = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / 360), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / 360)}
    for T in range(1, 31):
        c = np.interp(T, [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")])
        known[float(T)] = (1 - c * sum(known[float(u)] for u in range(1, T))) / (1 + c)
    ts = np.array([0.0] + sorted(known))
    return float(-np.interp(years, ts, np.log([1.0] + [known[t] for t in sorted(known)])) / years)


def bs(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def marks(date, expiry, kp, kc):
    S = float(PRICES[(PRICES.ticker == "HLD") & (PRICES.date == date)].close.iloc[0])
    T = (pd.Timestamp(expiry) - pd.Timestamp(date)).days / 365
    r, v = zero(date, T), vol(date)
    V = lambda s=S, t=T, rr=r, vv=v: s + bs("put", s, kp, t, rr, vv) - bs("call", s, kc, t, rr, vv)  # noqa: E731
    h = 1e-4
    return {"spot": S, "years": T, "rate": r, "vol": v, "value": V(),
            "delta": (V(s=S * (1 + h)) - V(s=S * (1 - h))) / (2 * h * S),
            "gamma": (V(s=S * (1 + 1e-3)) - 2 * V() + V(s=S * (1 - 1e-3))) / (1e-3 * S) ** 2,
            "vega": (V(vv=v + h) - V(vv=v - h)) / (2 * h), "theta": -(V(t=T + h) - V(t=T - h)) / (2 * h),
            "rho": (V(rr=r + h) - V(rr=r - h)) / (2 * h)}


def ref_attribution(a, b, n):
    dS = b["spot"] - a["spot"]
    t = {"delta": a["delta"] * dS, "gamma": 0.5 * a["gamma"] * dS ** 2, "vega": a["vega"] * (b["vol"] - a["vol"]),
         "theta": a["theta"] * (a["years"] - b["years"]), "rho": a["rho"] * (b["rate"] - a["rate"])}
    act = b["value"] - a["value"]
    out = {k: n * x for k, x in t.items()}
    out.update(actual=n * act, residual=n * (act - sum(t.values())), shares_alone=n * dS)
    return out


def got_marks(s, date, expiry, kp, kc):
    got = s.call("collar_marks", PRICES, CURVES, date, expiry, kp, kc)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS), f"`collar_marks(...)` should return a dict with {KEYS}; it returned {short(got)}.")
    return got


def compare_marks(got, want, label):
    for k in ("spot", "years"):
        expect.close(got[k], want[k], tol=1e-9, what=f"collar_marks({label})['{k}']")
    expect.close(got["rate"], want["rate"], kind="rate", tol=1e-9, what=f"collar_marks({label})['rate']")
    expect.close(got["vol"], want["vol"], kind="numerical", what=f"collar_marks({label})['vol']")
    expect.close(got["value"], want["value"], tol=1e-7, what=f"collar_marks({label})['value']")
    for k in ("delta", "vega", "theta", "rho"):
        expect.close(got[k], want[k], rel=1e-5, tol=1e-7, what=f"collar_marks({label})['{k}']")
    expect.close(got["gamma"], want["gamma"], rel=1e-4, tol=1e-8, what=f"collar_marks({label})['gamma']")


@check("The collar's marks on 10 August and 30 October", concept="deriv.delta_gamma",
       feedback="Spot is the day's close; years the calendar days to expiry over 365; rate and volatility as in C7.7. The "
       "value is share + put - call and every Greek is the put's less the call's, with the share adding 1 to delta.")
def two_marks(s):
    for date in ("2026-08-10", "2026-10-30"):
        compare_marks(got_marks(s, date, "2028-08-10", 32.0, 50.0), marks(date, "2028-08-10", 32.0, 50.0), f"prices, curves, '{date}', ...")


@check("The attribution from 10 August to 30 October", concept="calc.taylor",
       feedback="Each term uses the Greeks on the start date: delta x dS, half gamma x dS^2, vega x dvol, theta x the years "
       "that passed (start's years less end's), rho x drate; all per share times the shares. The residual is the actual "
       "change in value less the five terms.")
def isobel(s):
    a, b = marks("2026-08-10", "2028-08-10", 32.0, 50.0), marks("2026-10-30", "2028-08-10", 32.0, 50.0)
    got = s.call("attribution", got_marks(s, "2026-08-10", "2028-08-10", 32.0, 50.0), got_marks(s, "2026-10-30", "2028-08-10", 32.0, 50.0), 1_500_000)
    expect.true(isinstance(got, dict) and all(k in got for k in TERMS), f"`attribution(...)` should return a dict with {TERMS}; it returned {short(got)}.")
    for k, want in ref_attribution(a, b, 1_500_000).items():
        expect.close(got[k], want, tol=2.0, what=f"attribution(start, end, 1500000)['{k}']")


@check("The terms and the residual add up to the change in value", category="edge", concept="calc.gradient",
       feedback="The residual is defined as whatever the five Taylor terms leave out, so the five terms and the residual must "
       "add to the actual change exactly.")
def adds_up(s):
    a = {"spot": 50.0, "years": 1.0, "rate": 0.03, "vol": 0.3, "value": 49.0, "delta": 0.3, "gamma": -0.01, "vega": -5.0,
         "theta": 1.5, "rho": -40.0}
    b = dict(a, spot=55.0, years=0.9, rate=0.031, vol=0.28, value=50.1)
    got = s.call("attribution", a, b, 1000)
    total = sum(got[k] for k in ("delta", "gamma", "vega", "theta", "rho", "residual"))
    expect.close(total, got["actual"], tol=1e-6, what="the five terms plus the residual")
    expect.close(got["theta"], 1000 * 1.5 * 0.1, tol=1e-9, what="attribution(...)['theta'] when 0.1 years passed")
    expect.close(got["gamma"], 1000 * 0.5 * -0.01 * 25, tol=1e-9, what="attribution(...)['gamma'] for a 5-point move")


@check("Another collar, other dates", concept="deriv.vega_theta_rho",
       feedback="Nothing may be fixed to Isobel's strikes or dates: marks come from the dates and strikes you are given, and "
       "the attribution from whichever two marks it receives.")
def other(s):
    a, b = marks("2026-06-30", "2027-06-30", 36.0, 52.0), marks("2026-09-30", "2027-06-30", 36.0, 52.0)
    ga, gb = got_marks(s, "2026-06-30", "2027-06-30", 36.0, 52.0), got_marks(s, "2026-09-30", "2027-06-30", 36.0, 52.0)
    compare_marks(gb, b, "prices, curves, '2026-09-30', '2027-06-30', 36.0, 52.0")
    got = s.call("attribution", ga, gb, 200_000)
    for k, want in ref_attribution(a, b, 200_000).items():
        expect.close(got[k], want, tol=0.5, what=f"attribution(another collar)['{k}']")


@check("The tables you are given are not changed", category="edge", concept="deriv.delta_gamma",
       feedback="Filter and sort into new objects; never sort the prices or curves in place.")
def untouched(s):
    small = PRICES[PRICES["ticker"].isin(["HLD"])].copy()
    s.expect_no_mutation("collar_marks", small, CURVES[CURVES["currency"] == "EUR"].copy(), "2026-08-10", "2028-08-10", 32.0, 50.0)


@check("The shares alone and the actual change", concept="deriv.delta_gamma",
       feedback="shares_alone is the shares times the change in the share price; actual is the shares times the change in the "
       "position's value per share (share + put - call), not the sum of the Taylor terms.")
def totals(s):
    a, b = marks("2026-08-10", "2028-08-10", 32.0, 50.0), marks("2026-10-30", "2028-08-10", 32.0, 50.0)
    got = s.call("attribution", got_marks(s, "2026-08-10", "2028-08-10", 32.0, 50.0), got_marks(s, "2026-10-30", "2028-08-10", 32.0, 50.0), 1_500_000)
    expect.close(got["shares_alone"], 1_500_000 * (b["spot"] - a["spot"]), tol=1e-6, what="attribution(...)['shares_alone']")
    expect.close(got["actual"], 1_500_000 * (b["value"] - a["value"]), tol=2.0, what="attribution(...)['actual']")


@check("Greeks at the start explain most of the change", category="numerical", concept="calc.taylor",
       feedback="With the Greeks of 10 August the five Taylor terms should explain about nine tenths of the change to 30 "
       "October; a residual larger than the change itself means a term has the wrong sign or units.")
def residual_small(s):
    got = s.call("attribution", got_marks(s, "2026-08-10", "2028-08-10", 32.0, 50.0), got_marks(s, "2026-10-30", "2028-08-10", 32.0, 50.0), 1_500_000)
    expect.true(abs(got["residual"]) < 0.2 * abs(got["actual"]), f"The residual, {got['residual']:,.0f}, is too large beside the actual change, {got['actual']:,.0f}.")
