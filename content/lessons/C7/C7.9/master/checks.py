import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from qcheck import check, expect, short

DIRTY = pd.read_csv("index_quotes_dirty.csv")
S, T, R = 1139.57, 364 / 365, 0.033952
FIELDS = {"rejected_count": "number", "vol_1000": "number", "put_1000": "number", "atm_vol": "number", "flat_put_1000": "number",
          "skew_premium": "number", "implied_is_forecast": "bool", "explanation": "text"}


def price(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def valid(kind, S, K, T, r, p):
    cash = K * math.exp(-r * T)
    lo, hi = (max(S - cash, 0.0), S) if kind == "call" else (max(cash - S, 0.0), cash)
    return lo < p < hi


def ref_smile(q, S, T, r):
    keep = [(K, k, p) for K, k, p in zip(q.strike, q.kind, q.price) if valid(k, S, K, T, r, p)]
    keep.sort()
    return {float(K): brentq(lambda v: price(k, S, K, T, r, v) - p, 1e-6, 5.0, xtol=1e-14) for K, k, p in keep}


def ref_vol(sm, K):
    ks = sorted(sm)
    return float(np.interp(K, ks, [sm[k] for k in ks]))


def sheet(seed):
    rng = np.random.default_rng(seed)
    S0, T0, r0 = float(rng.uniform(50, 3000)), float(rng.uniform(0.25, 2)), float(rng.uniform(0, 0.06))
    a = float(rng.uniform(0.15, 0.5))
    rows = []
    for pct in np.linspace(0.65, 1.35, 15):
        K = round(float(pct * S0), 2)
        kind = "put" if K < S0 else "call"
        v = a - 0.3 * math.log(K / S0) + 0.1 * math.log(K / S0) ** 2
        rows.append({"strike": K, "kind": kind, "price": round(price(kind, S0, K, T0, r0, v), 4)})
    q = pd.DataFrame(rows)
    bad = rng.choice(np.arange(1, 14), 3, replace=False)
    q.loc[bad[0], "price"] = 0.0
    q.loc[bad[1], "price"] = round(S0 * 1.01, 2) if q.loc[bad[1], "kind"] == "call" else round(q.loc[bad[1], "strike"] * 1.01, 2)
    q.loc[bad[2], "price"] = -1.0
    q = pd.concat([q, pd.DataFrame([{"strike": round(0.5 * S0, 2), "kind": "call", "price": round(0.4 * S0, 2)}])], ignore_index=True)
    return q.sample(frac=1, random_state=int(seed % 1000)).reset_index(drop=True), S0, T0, r0


def smile_of(s, q, S0, T0, r0, label):
    got = s.call("implied_smile", q, S0, T0, r0)
    expect.true(isinstance(got, pd.DataFrame) and "vol" in got.columns, f"`implied_smile({label})` should return a DataFrame with a vol column; it returned {short(got)}.")
    return got


@check("The bank's sheet, cleaned", concept="deriv.implied_vol",
       feedback="Leave out every quote on or outside its no-arbitrage bounds (a call must be strictly between "
       "max(S - K e^{-rT}, 0) and S, a put between max(K e^{-rT} - S, 0) and K e^{-rT}); solve the rest and sort by strike.")
def cleaned(s):
    got = smile_of(s, DIRTY, S, T, R, "the bank's sheet, ...")
    want = ref_smile(DIRTY, S, T, R)
    expect.seq_close(list(got.index), list(want), tol=1e-9, what="implied_smile(the bank's sheet, ...).index")
    expect.seq_close(list(got["vol"]), list(want.values()), tol=1e-7, what="implied_smile(the bank's sheet, ...)['vol']")


@check("Interpolation in strike, and nothing outside the quotes", concept="deriv.vol_smile",
       feedback="Between quoted strikes, join the two neighbouring volatilities by a straight line in strike; at a quoted strike "
       "return its own; outside the quoted range raise ValueError rather than extrapolate.")
def interpolation(s):
    sm = smile_of(s, DIRTY, S, T, R, "the bank's sheet, ...")
    want = ref_smile(DIRTY, S, T, R)
    for K in (1000.0, 1026.0, 1200.0):
        expect.close(s.call("vol_at", sm, K), ref_vol(want, K), tol=1e-7, what=f"vol_at(smile, {K})")
    expect.raises(ValueError, s.fn("vol_at"), sm, 700.0, what="vol_at(smile, 700.0)")
    expect.raises(ValueError, s.fn("vol_at"), sm, 1500.0, what="vol_at(smile, 1500.0)")


@check("FINDINGS for the 1,000 put", concept="deriv.vol_smile",
       feedback="rejected_count: the quotes with no implied volatility; vol_1000 and atm_vol from vol_at; put_1000 and "
       "flat_put_1000 are Black-Scholes puts struck at 1,000 at those two volatilities; the skew premium is their difference.")
def findings(s):
    found = s.findings(FIELDS)
    want = ref_smile(DIRTY, S, T, R)
    v1000, atm = ref_vol(want, 1000.0), ref_vol(want, 1140.0)
    expect.close(found["rejected_count"], len(DIRTY) - len(want), tol=0, what='FINDINGS["rejected_count"]')
    expect.close(found["vol_1000"], v1000, tol=1e-7, what='FINDINGS["vol_1000"]')
    expect.close(found["atm_vol"], atm, tol=1e-7, what='FINDINGS["atm_vol"]')
    expect.close(found["put_1000"], price("put", S, 1000.0, T, R, v1000), tol=1e-5, what='FINDINGS["put_1000"]')
    expect.close(found["flat_put_1000"], price("put", S, 1000.0, T, R, atm), tol=1e-5, what='FINDINGS["flat_put_1000"]')
    expect.close(found["skew_premium"], float(found["put_1000"]) - float(found["flat_put_1000"]), tol=1e-9, what='FINDINGS["skew_premium"]')
    expect.true(found["implied_is_forecast"] is False or str(found["implied_is_forecast"]) == "False",
                'FINDINGS["implied_is_forecast"]: is a price for protection a forecast?')


@check("Hidden check", hidden=True, category="edge", concept="deriv.implied_vol",
       feedback="Hidden sheets arrive shuffled, with a zero price, a negative price, a price above the upper bound and a deep "
       "call below its intrinsic value. Every one of those must be left out, every good quote kept, and the result sorted by "
       "strike.")
def hidden_sheets(s):
    for seed in (20261260, 20261261, 20261262):
        q, S0, T0, r0 = sheet(seed)
        got = smile_of(s, q, S0, T0, r0, "a hidden sheet, ...")
        want = ref_smile(q, S0, T0, r0)
        expect.seq_close(list(got.index), list(want), tol=1e-9, what="implied_smile(a hidden sheet, ...).index")
        expect.seq_close(list(got["vol"]), list(want.values()), tol=1e-7, what="implied_smile(a hidden sheet, ...)['vol']")


@check("Hidden check", hidden=True, category="numerical", concept="deriv.vol_smile",
       feedback="On a hidden sheet, a strike between two quotes must take the straight-line volatility between those two "
       "neighbours in strike, not the nearest quote's, and not a line through log strikes or prices.")
def hidden_interp(s):
    q, S0, T0, r0 = sheet(20261263)
    sm = smile_of(s, q, S0, T0, r0, "a hidden sheet, ...")
    want = ref_smile(q, S0, T0, r0)
    ks = sorted(want)
    for a, b in zip(ks[2:6], ks[3:7]):
        K = a + 0.37 * (b - a)
        expect.close(s.call("vol_at", sm, K), ref_vol(want, K), tol=1e-7, what="vol_at(a hidden smile, a strike between quotes)")


@check("A quoted strike keeps its own volatility", category="edge", concept="deriv.implied_vol",
       feedback="At a strike on the cleaned sheet, vol_at returns that quote's implied volatility exactly, with no smoothing.")
def quoted(s):
    sm = smile_of(s, DIRTY, S, T, R, "the bank's sheet, ...")
    want = ref_smile(DIRTY, S, T, R)
    for K in (969.0, 1140.0, 1367.0):
        expect.close(s.call("vol_at", sm, K), want[K], tol=1e-7, what=f"vol_at(smile, {K})")


@check("The skew premium is positive", concept="deriv.vol_smile",
       feedback="Below the money the smile's volatility is above the at-the-money one, so the 1,000 put at its own volatility "
       "costs more than at the at-the-money volatility; a negative premium means the two volatilities were swapped.")
def premium_sign(s):
    found = s.findings(FIELDS)
    expect.true(float(found["skew_premium"]) > 0 and float(found["vol_1000"]) > float(found["atm_vol"]),
                'FINDINGS["skew_premium"] should be positive, with vol_1000 above atm_vol.')
