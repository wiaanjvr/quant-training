import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
R = LEVELS.pct_change().iloc[1:]


def ref_es(x, c):
    """Sorted-order route: the quantile by linear interpolation, then every return at or below it."""
    s = np.sort(np.asarray(x, dtype=float))
    h = (len(s) - 1) * (1 - c)
    lo = int(math.floor(h))
    q = s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])
    return -s[s <= q].mean()


def ref_binomial(n, x, p):
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(x, n + 1))


def xlogy(k, p):
    return k * math.log(p) if k else 0.0


def ref_kupiec(n, x, c):
    p, ph = 1 - c, x / n
    lr = -2 * (xlogy(n - x, 1 - p) + xlogy(x, p) - xlogy(n - x, 1 - ph) - xlogy(x, ph))
    return lr, stats.chi2.sf(lr, 1)


def ref_christoffersen(flags):
    f = [int(bool(v)) for v in flags]
    pairs = list(zip(f[:-1], f[1:]))
    n = {(i, j): pairs.count((i, j)) for i in (0, 1) for j in (0, 1)}
    pi = (n[0, 1] + n[1, 1]) / len(pairs)
    p01 = n[0, 1] / (n[0, 0] + n[0, 1]) if n[0, 0] + n[0, 1] else 0.0
    p11 = n[1, 1] / (n[1, 0] + n[1, 1]) if n[1, 0] + n[1, 1] else 0.0
    lr = -2 * (xlogy(n[0, 0] + n[1, 0], 1 - pi) + xlogy(n[0, 1] + n[1, 1], pi)
               - xlogy(n[0, 0], 1 - p01) - xlogy(n[0, 1], p01) - xlogy(n[1, 0], 1 - p11) - xlogy(n[1, 1], p11))
    return lr, stats.chi2.sf(lr, 1)


def pair(s, name, args, expected, label, rel=1e-9):
    got = s.call(name, *args)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`{name}({label})` should return a tuple (lr, p_value); it "
                f"returned {short(got)}.")
    expect.close(float(got[0]), expected[0], rel=rel, tol=1e-10, what=f"{name}({label})[0]")
    expect.close(float(got[1]), expected[1], rel=rel, tol=1e-12, what=f"{name}({label})[1]")


@check("Expected Shortfall of the index", concept="risk.expected_shortfall",
       feedback="Find the VaR quantile with np.quantile (linear interpolation), keep the returns at or below it (<=), and "
       "report minus their mean: a positive loss, at least as large as the VaR.")
def es_index(s):
    for c in (0.95, 0.99, 0.975):
        expect.close(s.call("expected_shortfall", R, c), ref_es(R, c), rel=1e-12, what=f"expected_shortfall(returns, {c})")


@check("A short list, by hand; a bad confidence", category="edge", concept="risk.expected_shortfall",
       feedback="Accept a list. Eleven returns at 75%: the quantile is -0.01, so the tail is -0.05, -0.03 and -0.02, and "
       "ES is 0.0333. A confidence of 95 is a percentage: raise ValueError.")
def es_small(s):
    r = [-0.05, -0.03, -0.02, 0.00, 0.01, 0.01, 0.02, 0.02, 0.03, 0.04, 0.05]
    expect.close(s.call("expected_shortfall", r, 0.75), 0.1 / 3, rel=1e-12, what="expected_shortfall(eleven returns, 0.75)")
    expect.raises(ValueError, s.fn("expected_shortfall"), list(r), 95, what="expected_shortfall(eleven returns, 95)")


@check("Four months in twelve: the exact test", concept="risk.var_backtesting",
       feedback="P(X >= x) for a binomial with n periods and probability 1 - confidence: include x itself. "
       "binom.sf(x, ...) gives P(X > x) and leaves it out.")
def binomial(s):
    for n, x, c in ((12, 4, 0.95), (12, 3, 0.95), (532, 30, 0.95), (250, 0, 0.99)):
        expect.close(s.call("binomial_tail", n, x, c), ref_binomial(n, x, 1 - c), rel=1e-9, tol=1e-15,
                     what=f"binomial_tail({n}, {x}, {c})")


@check("Kupiec's test", concept="stat.p_values",
       feedback="LR = -2 [log-likelihood at p = 1 - confidence - log-likelihood at x / n], compared with a chi-square with one "
       "degree of freedom (its upper tail, stats.chi2.sf).")
def kupiec_values(s):
    for n, x, c in ((12, 4, 0.95), (532, 30, 0.95), (532, 11, 0.99)):
        pair(s, "kupiec", (n, x, c), ref_kupiec(n, x, c), f"{n}, {x}, {c}")


@check("No exceedances, or nothing but exceedances", category="edge", concept="risk.var_backtesting",
       feedback="With x = 0 or x = n a term is 0 x log 0, which is 0 by convention: compute it as 0 rather than letting "
       "numpy return NaN. x must lie between 0 and n, and n must be positive: raise ValueError otherwise.")
def kupiec_edges(s):
    pair(s, "kupiec", (250, 0, 0.99), ref_kupiec(250, 0, 0.99), "250, 0, 0.99")
    pair(s, "kupiec", (20, 20, 0.95), ref_kupiec(20, 20, 0.95), "20, 20, 0.95")
    expect.raises(ValueError, s.fn("kupiec"), 10, 11, 0.95, what="kupiec(10, 11, 0.95)")
    expect.raises(ValueError, s.fn("kupiec"), 0, 0, 0.95, what="kupiec(0, 0, 0.95)")


@check("Exceedances that come in pairs", concept="risk.var_backtesting",
       feedback="Count the four kinds of consecutive pairs (no-no, no-yes, yes-no, yes-yes) over the n - 1 transitions; "
       "compare the chance of an exceedance after an exceedance with the chance after a quiet day.")
def christoffersen_pairs(s):
    flags = [False] * 200
    for start in (20, 60, 61, 120, 121, 150, 180, 181):
        flags[start] = True
    pair(s, "christoffersen", (flags,), ref_christoffersen(flags), "two hundred days with exceedances in pairs")
    rng = np.random.default_rng(20261230)
    spread = list(rng.random(532) < 0.05)
    pair(s, "christoffersen", (spread,), ref_christoffersen(spread), "532 days of independent exceedances")


@check("No exceedance ever follows another", category="edge", concept="risk.var_backtesting",
       feedback="When no exceedance is followed by another, or there are none at all, the factor for an exceedance after "
       "an exceedance has no data and is dropped (0 log 0 = 0); the statistic must be a number, not NaN.")
def christoffersen_edges(s):
    alone = [0] * 100
    for d in (10, 40, 70):
        alone[d] = 1
    pair(s, "christoffersen", (alone,), ref_christoffersen(alone), "three isolated exceedances in 100 days")
    pair(s, "christoffersen", ([0] * 60,), (0.0, 1.0), "sixty days without an exceedance")


@check("The inputs are left as they were", category="quality", concept="risk.historical_var",
       feedback="Sorting the returns or the exceedance list in place changes the caller's data: work on copies.")
def no_mutation(s):
    s.expect_no_mutation("expected_shortfall", R.copy(), 0.99)
    s.expect_no_mutation("christoffersen", [True, False, False, True, True, False] * 10)
