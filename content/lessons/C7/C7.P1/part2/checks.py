import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect, short

CURVES = pd.read_csv("yield_curves.csv")
KEYS = ["price", "delta", "gamma", "vega", "theta", "rho"]


def quotes_of(currency, day):
    q = CURVES[(CURVES.currency == currency) & (CURVES.date == day)]
    return {t: float(y) for t, y in zip(q.tenor, q["yield"])}


def ref_zero(q, currency, years):
    f = 1 if currency == "EUR" else 2
    basis = 360 if currency in ("USD", "EUR") else 365
    known = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    running = 0.0
    for T in [k / f for k in range(1, 30 * f + 1)]:
        if T >= 1:
            c = np.interp(T, [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]) / f
            known[T] = (1 - c * running) / (1 + c)
        running += known[T]
    ts = np.array([0.0] + sorted(known))
    return float(-np.interp(years, ts, np.log([1.0] + [known[t] for t in ts[1:]])) / years)


def price(kind, S, K, T, r, v, q=0.0):
    F = S * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def ref_risk(kind, S, K, T, r, v, q=0.0):
    """Greeks by Richardson-extrapolated central differences of the price: no closed form shared with the player."""
    def d(f, x, h):
        return (4 * (f(x + h / 2) - f(x - h / 2)) / h - (f(x + h) - f(x - h)) / (2 * h)) / 3
    P = lambda S=S, T=T, r=r, v=v: price(kind, S, K, T, r, v, q)  # noqa: E731
    h = 0.02 * S * v * math.sqrt(T)
    second = lambda h: (P(S=S + h) - 2 * P() + P(S=S - h)) / (h * h)  # noqa: E731
    return {"price": P(), "delta": d(lambda x: P(S=x), S, 1e-3 * S),
            "gamma": (4 * second(h / 2) - second(h)) / 3,
            "vega": d(lambda x: P(v=x), v, 1e-3), "theta": -d(lambda x: P(T=x), T, 1e-4 * T), "rho": d(lambda x: P(r=x), r, 1e-3)}


def ref_shock(kind, S, K, T, r, v, ds, dv, q=0.0):
    R = ref_risk(kind, S, K, T, r, v, q)
    dS = S * ds
    return price(kind, S * (1 + ds), K, T, r, v + dv, q) - R["price"], R["delta"] * dS + 0.5 * R["gamma"] * dS * dS + R["vega"] * dv


CASES = [("put", 46.14, 32.0, 650 / 365, 0.025388, 0.4549, 0.0), ("call", 46.14, 50.0, 650 / 365, 0.025388, 0.4549, 0.0),
         ("call", 1139.57, 1026.0, 364 / 365, 0.033952, 0.3055, 0.012), ("put", 0.9, 1.0, 0.1, 0.07, 0.8, 0.0)]


def compare(got, want, label):
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS), f"`option_risk({label})` should be a dict with {KEYS}; it gave {short(got)}.")
    for k in KEYS:
        expect.close(got[k], want[k], rel=1e-6 if k != "gamma" else 1e-5, tol=1e-9, what=f"option_risk({label})['{k}']")


@check("The rate and time to an option's expiry", concept="deriv.black_scholes",
       feedback="Years are calendar days over 365; the rate is -ln P(years) / years off the curve vh_curves builds from the "
       "quotes for the option's currency.")
def rate(s):
    for currency, settle, expiry in (("EUR", "2026-10-30", "2028-08-10"), ("USD", "2026-10-30", "2027-10-29"), ("ZAR", "2025-03-31", "2031-01-15")):
        got = s.call("option_rate", quotes_of(currency, settle), currency, settle, expiry)
        years = (pd.Timestamp(expiry) - pd.Timestamp(settle)).days / 365
        expect.close(got[0], years, tol=1e-12, what=f"option_rate(..., '{currency}', '{settle}', '{expiry}')[0]")
        expect.close(got[1], ref_zero(quotes_of(currency, settle), currency, years), kind="rate", tol=1e-9, what=f"option_rate(..., '{currency}', ...)[1]")


@check("Price and Greeks in the firm's units", concept="deriv.delta_gamma",
       feedback="Black-Scholes-Merton with income; delta, gamma, vega per 1.00 of volatility, theta per year of time passing "
       "and rho per 1.00 of rate, the plain derivatives of C7.8.")
def risk(s):
    for case in CASES:
        compare(s.call("option_risk", *case[:6], income=case[6]), ref_risk(*case), f"'{case[0]}', {case[1]}, {case[2]}, ...")


@check("A shock, fully and by the Greeks", concept="deriv.greeks_numerical",
       feedback="Full: the price at spot x (1 + spot_move) and vol + vol_move, less the price. Estimate: delta dS + gamma "
       "dS^2 / 2 + vega dvol, all at the starting point, with dS = spot x spot_move.")
def shock(s):
    for case, ds, dv in ((CASES[0], -0.3, 0.10), (CASES[1], 0.2, -0.05)):
        got = s.call("option_shock", *case[:6], ds, dv, income=case[6])
        want = ref_shock(*case[:6], ds, dv, case[6])
        expect.close(got[0], want[0], tol=1e-8, what=f"option_shock('{case[0]}', ..., {ds}, {dv})[0]")
        expect.close(got[1], want[1], rel=1e-5, tol=1e-8, what=f"option_shock('{case[0]}', ..., {ds}, {dv})[1]")


def good(kind, spot, strike, years, rate, vol, income=0.0):
    S, K, T, r, v = spot, strike, years, rate, vol
    return ref_risk(kind, S, K, T, r, v, income)


def swapped(kind, spot, strike, years, rate, vol, income=0.0):
    S, K, T, r, v = spot, strike, years, rate, vol
    """Fault: N(d1) and N(d2) exchanged in the price."""
    sd = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - income + v * v / 2) * T) / sd
    d2 = d1 - sd
    out = dict(ref_risk(kind, S, K, T, r, v, income))
    if kind == "call":
        out["price"] = S * math.exp(-income * T) * norm.cdf(d2) - K * math.exp(-r * T) * norm.cdf(d1)
    else:
        out["price"] = K * math.exp(-r * T) * norm.cdf(-d1) - S * math.exp(-income * T) * norm.cdf(-d2)
    return out


def rho_sign(kind, spot, strike, years, rate, vol, income=0.0):
    S, K, T, r, v = spot, strike, years, rate, vol
    out = dict(ref_risk(kind, S, K, T, r, v, income))
    out["rho"] = -out["rho"]
    return out


def vega_points(kind, spot, strike, years, rate, vol, income=0.0):
    S, K, T, r, v = spot, strike, years, rate, vol
    out = dict(ref_risk(kind, S, K, T, r, v, income))
    out["vega"] = out["vega"] / 100
    return out


@check("Your tests pass on a correct option_risk", category="quality", concept="se.unit_tests",
       feedback="Each test should assert something true of any correct option_risk. Write at least three.")
def tests_pass(s):
    expect.true(len(s.tests()) >= 3, f"Write at least three test_ functions; there are {len(s.tests())}.")
    failed = [(n, m) for n, ok, m in s.run_tests({"option_risk": good}) if not ok]
    if failed:
        expect.true(False, f"`{failed[0][0]}` fails against a correct option_risk ({failed[0][1]}).")


@check("Your tests catch d1 and d2 swapped", category="quality", concept="deriv.black_scholes",
       feedback="A fact no formula with swapped d1 and d2 can satisfy: put-call parity on the prices, or a known value.")
def catch_swap(s):
    s.expect_tests_catch("option_risk", swapped, "has d1 and d2 swapped in its price")


@check("Your tests catch rho with the wrong sign", category="quality", concept="deriv.vega_theta_rho",
       feedback="Compare rho with a finite difference of the price in the rate, for a call or a put.")
def catch_rho(s):
    s.expect_tests_catch("option_risk", rho_sign, "reports rho with the wrong sign")


@check("Your tests catch vega per volatility point", category="quality", concept="deriv.greeks_numerical",
       feedback="Compare vega with a finite difference of the price in the volatility, per 1.00 of volatility.")
def catch_vega(s):
    s.expect_tests_catch("option_risk", vega_points, "reports vega per volatility point")


@check("Hidden check", hidden=True, category="numerical", concept="deriv.delta_gamma",
       feedback="Hidden options include one a week from expiry, one deep in the money with income, and one on an index in the "
       "thousands. Every Greek must be the exact derivative in the firm's units, whatever the scale.")
def hidden_options(s):
    for case in (("call", 100.0, 101.0, 7 / 365, 0.03, 0.25, 0.0), ("put", 50.0, 80.0, 2.5, 0.045, 0.35, 0.03),
                 ("call", 5210.0, 5000.0, 4.0, 0.04, 0.18, 0.02)):
        compare(s.call("option_risk", *case[:6], income=case[6]), ref_risk(*case), "a hidden option")


@check("Hidden check", hidden=True, category="numerical", concept="deriv.greeks_numerical",
       feedback="Hidden shocks move the spot up and down by large proportions with volatility moving the other way, on options "
       "with income. Full revaluation reprices at both new inputs at once; the estimate uses the Greeks at the starting point "
       "and the spot change in money, spot x spot_move.")
def hidden_shocks(s):
    for case, ds, dv in ((("put", 100.0, 90.0, 0.75, 0.04, 0.3, 0.02), 0.25, -0.08), (("call", 1139.57, 1254.0, 364 / 365, 0.033952, 0.233, 0.0), -0.4, 0.2)):
        got = s.call("option_shock", *case[:6], ds, dv, income=case[6])
        want = ref_shock(*case[:6], ds, dv, case[6])
        expect.close(got[0], want[0], tol=1e-8, what="option_shock(a hidden option)[0]")
        expect.close(got[1], want[1], rel=1e-5, tol=1e-8, what="option_shock(a hidden option)[1]")
