import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from qcheck import check, expect

S, Q, X, N = 46.14, 0.01, 0.8675617, 1_500_000
T28, R28, T27, R27 = 650 / 365, 0.0253878, 364 / 365, 0.0233126
Q28, Q27 = pd.read_csv("hld_quotes_2028.csv"), pd.read_csv("hld_quotes_2027.csv")
FIELDS = {k: "number" for k in ("put_vol", "call_vol", "position_value_gbp", "position_delta", "stress_minus_50_gbp",
                                "stress_minus_30_gbp", "stress_plus_30_gbp", "new_put_vol", "new_put_cost_eur", "new_put_cost_pct",
                                "stress_minus_30_with_new_put_gbp", "stress_minus_30_delta_gamma_gbp", "position_vega_eur")}


def price(kind, s, K, T, r, v, q):
    F = s * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def vol_at(sheet, s, T, r, q, K):
    pts = sorted((float(k), brentq(lambda v: price(kind, s, k, T, r, v, q) - p, 1e-6, 5.0, xtol=1e-14))
                 for k, kind, p in zip(sheet.strike, sheet.kind, sheet.price))
    return float(np.interp(K, [a for a, _ in pts], [b for _, b in pts]))


def V(s, vp, vc):
    return s + price("put", s, 32.0, T28, R28, vp, Q) - price("call", s, 50.0, T28, R28, vc, Q)


@check("The smile's volatility at a strike", concept="deriv.vol_smile",
       feedback="Solve every quote on the sheet for its implied volatility with the sheet's rate and the 0.01 income, then "
       "join neighbouring strikes by straight lines: the 32 and 50 strikes are quoted, 41.50 lies between two quotes.")
def smile(s):
    for K in (32.0, 50.0, 41.5, 67.3):
        expect.close(s.call("smile_vol", Q28, S, T28, R28, Q, K), vol_at(Q28, S, T28, R28, Q, K), tol=1e-7, what=f"smile_vol(the 2028 sheet, ..., {K})")
    expect.raises(ValueError, s.fn("smile_vol"), Q28.copy(), S, T28, R28, Q, 75.0, what="smile_vol(the 2028 sheet, ..., 75.0)")


@check("The collar per share", concept="deriv.option_strategies",
       feedback="The share plus the bought put less the sold call, each by Black-Scholes-Merton with the income yield, each at "
       "its own volatility.")
def collar(s):
    for args in ((46.14, T28, R28, Q, 32.0, 0.52, 50.0, 0.46), (30.0, 1.2, 0.03, 0.0, 28.0, 0.6, 40.0, 0.5)):
        want = args[0] + price("put", args[0], args[4], args[1], args[2], args[5], args[3]) - price("call", args[0], args[6], args[1], args[2], args[7], args[3])
        expect.close(s.call("collar_value", *args), want, tol=1e-9, what=f"collar_value{args}")


@check("FINDINGS: the position marked to the smile", concept="deriv.vol_smile",
       feedback="Mark the put and the call at the 2028 smile's volatility for their own strikes; the position is 1,500,000 "
       "times the collar's value per share, in sterling at 0.8675617; its delta is 1,500,000 x (1 + put delta - call delta), "
       "with the e^{-qT} factor.")
def marks(s):
    found = s.findings(FIELDS)
    vp, vc = vol_at(Q28, S, T28, R28, Q, 32.0), vol_at(Q28, S, T28, R28, Q, 50.0)
    expect.close(found["put_vol"], vp, tol=1e-7, what='FINDINGS["put_vol"]')
    expect.close(found["call_vol"], vc, tol=1e-7, what='FINDINGS["call_vol"]')
    expect.close(found["position_value_gbp"], N * V(S, vp, vc) * X, tol=1.0, what='FINDINGS["position_value_gbp"]')
    h = 1e-4 * S
    delta = (V(S + h, vp, vc) - V(S - h, vp, vc)) / (2 * h)
    expect.close(found["position_delta"], N * delta, tol=1.0, what='FINDINGS["position_delta"]')


@check("FINDINGS: the stresses", concept="calc.taylor",
       feedback="Revalue the whole position at spot x (1 + move), keeping each strike's volatility, the time and the rate; the "
       "change from today's value, in sterling. A Greeks estimate is not a stress.")
def stresses(s):
    found = s.findings(FIELDS)
    vp, vc = vol_at(Q28, S, T28, R28, Q, 32.0), vol_at(Q28, S, T28, R28, Q, 50.0)
    for move, key in ((-0.5, "stress_minus_50_gbp"), (-0.3, "stress_minus_30_gbp"), (0.3, "stress_plus_30_gbp")):
        expect.close(found[key], N * (V(S * (1 + move), vp, vc) - V(S, vp, vc)) * X, tol=1.0, what=f'FINDINGS["{key}"]')


@check("FINDINGS: the further put", concept="deriv.vega_theta_rho",
       feedback="The 41.50 put expiring 29 October 2027, at the 2027 smile's volatility for 41.50, on all 1,500,000 shares; "
       "per year its cost over the shares' value today, over 364 / 365 years; in the 30% fall it gains while the collar loses.")
def new_put(s):
    found = s.findings(FIELDS)
    vn = vol_at(Q27, S, T27, R27, Q, 41.5)
    p = price("put", S, 41.5, T27, R27, vn, Q)
    expect.close(found["new_put_vol"], vn, tol=1e-7, what='FINDINGS["new_put_vol"]')
    expect.close(found["new_put_cost_eur"], N * p, tol=1.0, what='FINDINGS["new_put_cost_eur"]')
    expect.close(found["new_put_cost_pct"], p / S / T27, tol=1e-7, what='FINDINGS["new_put_cost_pct"]')
    vp, vc = vol_at(Q28, S, T28, R28, Q, 32.0), vol_at(Q28, S, T28, R28, Q, 50.0)
    both = N * (V(S * 0.7, vp, vc) - V(S, vp, vc) + price("put", S * 0.7, 41.5, T27, R27, vn, Q) - p) * X
    expect.close(found["stress_minus_30_with_new_put_gbp"], both, tol=1.0, what='FINDINGS["stress_minus_30_with_new_put_gbp"]')


@check("Hidden check", hidden=True, category="numerical", concept="deriv.vol_smile",
       feedback="A hidden sheet arrives unsorted, for another share, rate and income. The smile must come from that sheet's own "
       "quotes and inputs, sorted by strike, with straight lines between neighbours.")
def hidden_sheet(s):
    rng = np.random.default_rng(20261290)
    S0, T0, r0, q0 = 120.0, 0.75, 0.04, 0.02
    F = S0 * math.exp((r0 - q0) * T0)
    rows = []
    for K in (80.0, 95.0, 110.0, 120.0, 135.0, 150.0):
        kind = "put" if K < S0 else "call"
        v = 0.3 - 0.2 * math.log(K / F)
        rows.append({"strike": K, "kind": kind, "price": round(price(kind, S0, K, T0, r0, v, q0), 2)})
    sheet = pd.DataFrame(rows).sample(frac=1, random_state=int(rng.integers(100))).reset_index(drop=True)
    for K in (85.0, 120.0, 141.0):
        expect.close(s.call("smile_vol", sheet, S0, T0, r0, q0, K), vol_at(sheet, S0, T0, r0, q0, K), tol=1e-7, what="smile_vol(a hidden sheet, ...)")


@check("Hidden check", hidden=True, category="edge", concept="deriv.option_strategies",
       feedback="At a quoted strike the smile returns that quote's own implied volatility; below the lowest strike it refuses; "
       "and a collar's value must use the income it is given, which lowers the forward and so changes both legs.")
def hidden_edges(s):
    expect.close(s.call("smile_vol", Q27, S, T27, R27, Q, 24.0), vol_at(Q27, S, T27, R27, Q, 24.0), tol=1e-7, what="smile_vol(the 2027 sheet, ..., 24.0)")
    expect.raises(ValueError, s.fn("smile_vol"), Q27.copy(), S, T27, R27, Q, 20.0, what="smile_vol(the 2027 sheet, ..., 20.0)")
    args = (55.0, 2.5, 0.02, 0.04, 40.0, 0.5, 70.0, 0.42)
    want = 55.0 + price("put", 55.0, 40.0, 2.5, 0.02, 0.5, 0.04) - price("call", 55.0, 70.0, 2.5, 0.02, 0.42, 0.04)
    expect.close(s.call("collar_value", *args), want, tol=1e-9, what="collar_value(a hidden collar with income)")


@check("FINDINGS: the Taylor estimate and the vega", concept="calc.taylor",
       feedback="From today's Greeks of share + put - call, each option at its own volatility: delta dS + gamma dS^2 / 2 with "
       "dS = -0.3 x 46.14, times 1,500,000, in sterling; and vega per 1.00 of volatility, the put's less the call's, in euros. "
       "The estimate sits beside the full revaluation, never in place of it.")
def taylor(s):
    found = s.findings(FIELDS)
    vp, vc = vol_at(Q28, S, T28, R28, Q, 32.0), vol_at(Q28, S, T28, R28, Q, 50.0)
    h = 1e-3 * S
    delta = (V(S + h, vp, vc) - V(S - h, vp, vc)) / (2 * h)
    gamma = (V(S + h, vp, vc) - 2 * V(S, vp, vc) + V(S - h, vp, vc)) / h ** 2
    dS = -0.3 * S
    expect.close(found["stress_minus_30_delta_gamma_gbp"], N * (delta * dS + 0.5 * gamma * dS * dS) * X, rel=1e-5,
                 what='FINDINGS["stress_minus_30_delta_gamma_gbp"]')
    vega = (price("put", S, 32.0, T28, R28, vp + 1e-5, Q) - price("put", S, 32.0, T28, R28, vp - 1e-5, Q)
            - price("call", S, 50.0, T28, R28, vc + 1e-5, Q) + price("call", S, 50.0, T28, R28, vc - 1e-5, Q)) / 2e-5
    expect.close(found["position_vega_eur"], N * vega, rel=1e-5, what='FINDINGS["position_vega_eur"]')
