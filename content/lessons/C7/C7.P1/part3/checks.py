import copy
import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect

CURVES = pd.read_csv("yield_curves.csv")
SETTLE = "2026-10-30"
FIELDS = {"isobel_value": "number", "isobel_crash": "number", "shares_crash": "number", "okafor_value": "number",
          "okafor_parallel": "number", "okafor_steepener": "number", "explanation": "text"}


def quotes(currency, day=SETTLE):
    q = CURVES[(CURVES.currency == currency) & (CURVES.date == day)]
    return {t: float(y) for t, y in zip(q.tenor, q["yield"])}


def ref_curve(q, currency):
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
    ls = np.log(np.array([1.0] + [known[t] for t in ts[1:]]))
    fwd = (ls[-2] - ls[-1]) / (ts[-1] - ts[-2])
    return lambda t: np.exp(np.where(np.asarray(t) <= ts[-1], np.interp(t, ts, ls), ls[-1] - fwd * (np.asarray(t) - ts[-1])))


def ref_bond(item, q, currency, settle):
    f, step, s = item["frequency"], pd.DateOffset(months=12 // item["frequency"]), pd.Timestamp(settle)
    dates = [pd.Timestamp(item["maturity"])]
    while dates[0] - step > s:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - s).days / (dates[0] - (dates[0] - step)).days
    t = (w + np.arange(len(dates))) / f
    cf = np.full(len(dates), 100 * item["coupon"] / f)
    cf[-1] += 100
    return float((cf * ref_curve(q, currency)(t) * np.exp(-item.get("spread", 0.0) * t)).sum())


def ref_option(item, S, v, qinc, quotes_, currency, settle):
    T = (pd.Timestamp(item["expiry"]) - pd.Timestamp(settle)).days / 365
    r = float(-np.log(ref_curve(quotes_, currency)(T)) / T)
    F = S * math.exp((r - qinc) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / item["strike"]) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - item["strike"] * norm.cdf(d1 - sd))
    return c if item["kind"] == "call" else c - math.exp(-r * T) * (F - item["strike"])


def ref_value(position, market, scenario=None):
    sc = scenario or {}
    q = {k: v + sc.get("quotes", {}).get(k, 0.0) for k, v in market["quotes"].items()}
    total = 0.0
    for item in position:
        name = item.get("underlying")
        S = market["spots"].get(name, 0.0) * (1 + sc.get("spot", {}).get(name, 0.0)) if name else 0.0
        v = market["vols"].get(name, 0.0) + sc.get("vol", {}).get(name, 0.0) if name else 0.0
        if item["type"] == "share":
            total += item["quantity"] * S
        elif item["type"] == "option":
            total += item["quantity"] * ref_option(item, S, v, market.get("income", {}).get(name, 0.0), q, market["currency"], market["settle"])
        else:
            total += item["face"] / 100 * ref_bond(item, q, market["currency"], market["settle"])
    return total


ISOBEL = [{"type": "share", "underlying": "HLD", "quantity": 1_500_000},
          {"type": "option", "underlying": "HLD", "kind": "put", "strike": 32.0, "expiry": "2028-08-10", "quantity": 1_500_000},
          {"type": "option", "underlying": "HLD", "kind": "call", "strike": 50.0, "expiry": "2028-08-10", "quantity": -1_500_000}]
EUR = {"settle": SETTLE, "currency": "EUR", "quotes": quotes("EUR"), "spots": {"HLD": 46.14}, "vols": {"HLD": 0.4549}}
CRASH = {"spot": {"HLD": -0.30}, "vol": {"HLD": 0.15}}
OKAFOR = [{"type": "bond", "coupon": 0.03875, "frequency": 2, "maturity": "2034-04-15", "spread": 0.0, "face": 8_000_000},
          {"type": "bond", "coupon": 0.03625, "frequency": 2, "maturity": "2029-04-15", "spread": 0.0, "face": -21_950_000}]
USD = {"settle": SETTLE, "currency": "USD", "quotes": quotes("USD"), "spots": {}, "vols": {}}
PARALLEL = {"quotes": {t: 0.01 for t in USD["quotes"]}}
STEEP = {"quotes": {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}}


@check("Isobel's position, before and after the crash", concept="deriv.black_scholes",
       feedback="Shares at the spot; each option by Black-Scholes at the underlying's spot and volatility with option_rate's "
       "time and rate; quantities negative for options sold. The crash multiplies the spot by 0.7 and adds 0.15 to the "
       "volatility.")
def isobel(s):
    expect.close(s.call("revalue", ISOBEL, EUR), ref_value(ISOBEL, EUR), tol=0.05, what="revalue(Isobel's position, the EUR market)")
    expect.close(s.call("revalue", ISOBEL, EUR, CRASH), ref_value(ISOBEL, EUR, CRASH), tol=0.05, what="revalue(Isobel's position, the EUR market, the crash)")


@check("The hedged Treasuries under curve scenarios", concept="fi.key_rate_duration",
       feedback="Bonds are face / 100 times the dirty price off the curve rebuilt from the moved quotes; a sold bond has a "
       "negative face. Tenors a scenario does not name do not move.")
def okafor(s):
    for sc in (None, PARALLEL, STEEP, {"quotes": {"5Y": 0.002}}):
        expect.close(s.call("revalue", OKAFOR, USD, sc), ref_value(OKAFOR, USD, sc), tol=0.05,
                     what=f"revalue(the Okafors' Treasuries, the USD market, {sc})")


@check("Nothing you are given is changed", category="edge", concept="se.reproducibility",
       feedback="Move a copy of the quotes, spots and volatilities: a revaluation that writes the shocked values back into the "
       "market makes every later figure wrong.")
def untouched(s):
    market, scenario = copy.deepcopy(EUR), copy.deepcopy(CRASH)
    s.fn("revalue")(ISOBEL, market, scenario)
    expect.true(market == EUR and scenario == CRASH, "`revalue` changed the market or the scenario it was given.")
    s.expect_no_mutation("revalue", copy.deepcopy(ISOBEL), copy.deepcopy(EUR), copy.deepcopy(CRASH))


@check("FINDINGS for the committee", concept="deriv.delta_hedging",
       feedback="Values with no scenario; each change is the value after the scenario less the value before, for the "
       "position named (the shares alone are the first instrument only).")
def findings(s):
    found = s.findings(FIELDS)
    iv, ov = ref_value(ISOBEL, EUR), ref_value(OKAFOR, USD)
    for key, want in (("isobel_value", iv), ("isobel_crash", ref_value(ISOBEL, EUR, CRASH) - iv),
                      ("shares_crash", -0.3 * 46.14 * 1_500_000), ("okafor_value", ov),
                      ("okafor_parallel", ref_value(OKAFOR, USD, PARALLEL) - ov), ("okafor_steepener", ref_value(OKAFOR, USD, STEEP) - ov)):
        expect.close(found[key], want, tol=0.1, what=f'FINDINGS["{key}"]')


@check("Hidden check", hidden=True, category="numerical", concept="fi.credit_spread",
       feedback="A hidden sterling position mixes two underlyings with income, options bought and sold on each, and gilts and a "
       "corporate bond with a spread, under a scenario that moves only some quotes, one spot and one volatility. Every "
       "instrument must read its own underlying, and anything the scenario does not name must stay where it was.")
def hidden_mixed(s):
    position = [{"type": "share", "underlying": "BWS", "quantity": 200_000},
                {"type": "option", "underlying": "BWS", "kind": "put", "strike": 9.0, "expiry": "2027-12-17", "quantity": 200_000},
                {"type": "option", "underlying": "LWO", "kind": "call", "strike": 9.5, "expiry": "2027-06-18", "quantity": -50_000},
                {"type": "share", "underlying": "LWO", "quantity": 50_000},
                {"type": "bond", "coupon": 0.0325, "frequency": 2, "maturity": "2028-12-07", "spread": 0.0, "face": 600_000},
                {"type": "bond", "coupon": 0.04, "frequency": 2, "maturity": "2029-09-01", "spread": 0.0185, "face": 400_000}]
    market = {"settle": SETTLE, "currency": "GBP", "quotes": quotes("GBP"), "spots": {"BWS": 10.59, "LWO": 8.38},
              "vols": {"BWS": 0.296, "LWO": 0.233}, "income": {"BWS": 0.0, "LWO": 0.045}}
    scenario = {"quotes": {"2Y": 0.004, "10Y": -0.002}, "spot": {"BWS": -0.25}, "vol": {"LWO": 0.08}}
    for sc in (None, scenario):
        expect.close(s.call("revalue", position, market, sc), ref_value(position, market, sc), tol=0.05, what="revalue(a hidden sterling position)")


@check("Hidden check", hidden=True, category="edge", concept="deriv.delta_hedging",
       feedback="On another date and currency, a position of a single option or a single sold bond must still value from that "
       "market's own settlement date and curve; an empty scenario changes nothing.")
def hidden_dates(s):
    market = {"settle": "2025-03-31", "currency": "ZAR", "quotes": quotes("ZAR", "2025-03-31"), "spots": {"AMM": 180.0}, "vols": {"AMM": 0.33}}
    for position in ([{"type": "option", "underlying": "AMM", "kind": "call", "strike": 200.0, "expiry": "2026-03-31", "quantity": 1_000}],
                     [{"type": "bond", "coupon": 0.0875, "frequency": 2, "maturity": "2035-02-28", "spread": 0.0, "face": -2_000_000}]):
        expect.close(s.call("revalue", position, market, {}), ref_value(position, market), tol=0.01, what="revalue(a hidden ZAR position, ..., {})")


@check("A scenario that names only some tenors", category="edge", concept="fi.key_rate_duration",
       feedback="Tenors the scenario does not name keep their quotes; the curve is rebuilt from all seven, so a move in one "
       "quote changes the discount factors around it.")
def partial(s):
    sc = {"quotes": {"5Y": 0.002}}
    expect.close(s.call("revalue", OKAFOR, USD, sc), ref_value(OKAFOR, USD, sc), tol=0.05, what="revalue(the Okafors' Treasuries, ..., a 5Y move)")
