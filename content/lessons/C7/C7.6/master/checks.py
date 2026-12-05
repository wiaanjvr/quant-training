import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect, short

QUOTES = pd.read_csv("bank_quotes.csv")
SPOT, RATE, YEARS = 38.07, 0.025135, 731 / 365
FIELDS = {"sheet_forward": "number", "carry_forward": "number", "borrow_charge": "number", "inconsistent_strike": "number",
          "zero_cost_cap": "number", "cap_shortfall": "number", "zero_cost_is_fair": "bool", "explanation": "text"}


def bs(kind, S, K, T, r, vol, q):
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if kind == "call":
        return S * math.exp(-q * T) * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return K * math.exp(-r * T) * norm.cdf(-d2) - S * math.exp(-q * T) * norm.cdf(-d1)


def sheet(seed, typos):
    """A rounded, smiling sheet with planted bad pairs: {strike: change to the call}."""
    rng = np.random.default_rng(seed)
    S, T = float(rng.uniform(20, 400)), float(rng.uniform(0.5, 3.0))
    r, q, atm = float(rng.uniform(0.0, 0.06)), float(rng.uniform(0.0, 0.03)), float(rng.uniform(0.15, 0.6))
    F = S * math.exp((r - q) * T)
    strikes = np.round(S * np.linspace(0.6, 1.5, 12), 0)
    rows = []
    for i, K in enumerate(strikes):
        vol = atm - 0.1 * math.log(K / F) + 0.05 * math.log(K / F) ** 2
        rows.append({"strike": float(K), "call": round(bs("call", S, K, T, r, vol, q), 2), "put": round(bs("put", S, K, T, r, vol, q), 2)})
    df = pd.DataFrame(rows)
    bad = []
    for position, change in typos:
        df.loc[position, "call"] = round(df.loc[position, "call"] + change * S / 50, 2)
        bad.append(float(df.loc[position, "strike"]))
    return df, S, T, r, q, sorted(bad)


def ref_cap(quotes, put_strike):
    q = quotes.sort_values("strike")
    target = float(q.loc[q["strike"] == put_strike, "put"].iloc[0])
    k, c = q["strike"].to_numpy(float), q["call"].to_numpy(float)
    for i in range(len(k) - 1):
        if c[i] >= target >= c[i + 1] and c[i] > c[i + 1]:
            return k[i] + (k[i + 1] - k[i]) * (c[i] - target) / (c[i] - c[i + 1])
    return None


def as_list(got, what):
    try:
        return sorted(float(x) for x in got)
    except TypeError:
        expect.true(False, f"`{what}` should be a list of strikes; it gave {short(got)}.")


@check("The forward each pair implies", concept="deriv.put_call_parity",
       feedback="Parity in forward form, C - P = e^{-rT} (F - K), solved for F, one value per row, indexed by strike in "
       "the sheet's order.")
def forwards(s):
    got = s.call("implied_forwards", QUOTES, RATE, YEARS)
    expect.true(isinstance(got, pd.Series), f"`implied_forwards(quotes, ...)` should return a Series; it returned {short(got)}.")
    expect.seq_close(list(got.index), list(QUOTES["strike"]), tol=1e-12, what="implied_forwards(quotes, ...).index")
    want = QUOTES["strike"] + (QUOTES["call"] - QUOTES["put"]) * math.exp(RATE * YEARS)
    expect.seq_close(list(got.to_numpy()), list(want), tol=1e-9, what="implied_forwards(quotes, rate, years)")


@check("The bad pair on the bank's sheet", concept="deriv.put_call_parity",
       feedback="Every pair on one sheet must imply the same forward. Compare each with the forward the sheet agrees on and "
       "report the strikes further away than the tolerance.")
def bad_pair(s):
    expect.equal(as_list(s.call("inconsistent_strikes", QUOTES, RATE, YEARS, 0.05), "inconsistent_strikes(...)"), [44.0],
                 what="inconsistent_strikes(quotes, 0.025135, 731 / 365, 0.05)")


@check("The zero-cost cap for the 32 put", concept="deriv.option_strategies",
       feedback="Find the neighbouring strikes whose call prices straddle the 32 put's price and interpolate the strike "
       "along the straight line between them.")
def cap(s):
    expect.close(s.call("zero_cost_cap", QUOTES, 32.0), ref_cap(QUOTES, 32.0), tol=1e-9, what="zero_cost_cap(quotes, 32.0)")
    expect.close(s.call("zero_cost_cap", QUOTES, 28.0), ref_cap(QUOTES, 28.0), tol=1e-9, what="zero_cost_cap(quotes, 28.0)")


@check("A cap the sheet cannot support is refused", category="edge", concept="deriv.option_strategies",
       feedback="When the put costs more than any quoted call, or less than all of them, no strike on the sheet makes the "
       "collar zero-cost: raise ValueError rather than extrapolating beyond the quotes.")
def refuse(s):
    expect.raises(ValueError, s.fn("zero_cost_cap"), QUOTES.copy(), 64.0, what="zero_cost_cap(quotes, 64.0)")
    expect.raises(ValueError, s.fn("zero_cost_cap"), QUOTES.copy(), 20.0, what="zero_cost_cap(quotes, 20.0)")


@check("FINDINGS for the bank's sheet", concept="deriv.put_call_parity",
       feedback="sheet_forward: the forward the consistent pairs imply; carry_forward: S e^{rT}; borrow_charge: "
       "r - ln(sheet_forward / S) / T; the bad strike; the zero-cost cap for the 32 put and its distance above 48; and "
       "whether the bank's 32/48 collar is fair at the bank's own prices.")
def findings(s):
    found = s.findings(FIELDS)
    fwd = QUOTES["strike"] + (QUOTES["call"] - QUOTES["put"]) * math.exp(RATE * YEARS)
    good = float(fwd[QUOTES["strike"] != 44.0].mean())
    expect.close(found["sheet_forward"], good, tol=0.01, what='FINDINGS["sheet_forward"]')
    expect.close(found["carry_forward"], SPOT * math.exp(RATE * YEARS), tol=1e-6, what='FINDINGS["carry_forward"]')
    expect.close(found["borrow_charge"], RATE - math.log(good / SPOT) / YEARS, tol=2e-4, what='FINDINGS["borrow_charge"]')
    expect.close(found["inconsistent_strike"], 44.0, tol=0, what='FINDINGS["inconsistent_strike"]')
    expect.close(found["zero_cost_cap"], ref_cap(QUOTES, 32.0), tol=1e-6, what='FINDINGS["zero_cost_cap"]')
    expect.close(found["cap_shortfall"], ref_cap(QUOTES, 32.0) - 48.0, tol=1e-6, what='FINDINGS["cap_shortfall"]')
    expect.true(found["zero_cost_is_fair"] is False or str(found["zero_cost_is_fair"]) == "False",
                'FINDINGS["zero_cost_is_fair"]: at the bank\'s own prices, is the 48 call worth what the 32 put is worth?')


@check("Hidden check", hidden=True, category="edge", concept="deriv.put_call_parity",
       feedback="On a hidden sheet two pairs are wrong in the same direction. A plain average of the implied forwards is "
       "pulled towards them, so good pairs look bad; the forward the sheet agrees on must come from a statistic the outliers "
       "cannot move, such as the median.")
def two_bad(s):
    for seed, typos in ((20261210, ((2, 0.6), (7, 0.8))), (20261211, ((4, -0.7), (9, -0.5))), (20261212, ((11, 0.9),))):
        df, S, T, r, q, bad = sheet(seed, typos)
        got = as_list(s.call("inconsistent_strikes", df, r, T, 0.05 * S / 50), "inconsistent_strikes(a hidden sheet, ...)")
        expect.equal(got, bad, what="inconsistent_strikes(a hidden sheet, ...)")


@check("Hidden check", hidden=True, category="correctness", concept="deriv.option_strategies",
       feedback="On hidden sheets with other spots, rates and maturities, the cap must come from the straight line between "
       "the two quoted calls that straddle the put's price, and every forward from parity on that row alone.")
def other_sheets(s):
    for seed in (20261213, 20261214, 20261215):
        df, S, T, r, q, _ = sheet(seed, ())
        for K in df["strike"].iloc[2:5]:
            want = ref_cap(df, K)
            if want is not None:
                expect.close(s.call("zero_cost_cap", df, float(K)), want, tol=1e-9, what="zero_cost_cap(a hidden sheet, ...)")
        got = s.call("implied_forwards", df, r, T)
        expect.seq_close(list(np.asarray(got, dtype=float)), list(df["strike"] + (df["call"] - df["put"]) * math.exp(r * T)),
                         tol=1e-9, what="implied_forwards(a hidden sheet, ...)")
