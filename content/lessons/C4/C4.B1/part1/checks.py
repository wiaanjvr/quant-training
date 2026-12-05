import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

MODELS = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
KEYS = ["total_return", "benchmark_total_return", "annual_geometric", "benchmark_annual_geometric", "annual_arithmetic",
        "benchmark_annual_arithmetic", "volatility", "benchmark_volatility", "active_arithmetic", "sharpe", "sharpe_se"]
INTERVAL = ((-0.091117, 0.001431), (0.078538, 0.001598))      # mean and spread over 200 seeds of the reference


def reference(r, b, f):
    days = [d for d in r.index if d in b.index and d in f.index and not any(math.isnan(x[d]) for x in (r, b, f))]
    r, b, f = [r[d] for d in days], [b[d] for d in days], [f[d] for d in days]
    n = len(days)

    def mean(x):
        return sum(x) / len(x)

    def sd(x):
        m = mean(x)
        return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))

    tot, btot = math.prod(1 + v for v in r) - 1, math.prod(1 + v for v in b) - 1
    e = [x - y for x, y in zip(r, f)]
    s = mean(e) / sd(e) * math.sqrt(252)
    return {"total_return": tot, "benchmark_total_return": btot, "annual_geometric": (1 + tot) ** (252 / n) - 1,
            "benchmark_annual_geometric": (1 + btot) ** (252 / n) - 1, "annual_arithmetic": 252 * mean(r),
            "benchmark_annual_arithmetic": 252 * mean(b), "volatility": sd(r) * math.sqrt(252),
            "benchmark_volatility": sd(b) * math.sqrt(252), "active_arithmetic": 252 * mean([x - y for x, y in zip(r, b)]),
            "sharpe": s, "sharpe_se": math.sqrt((252 + s * s / 2) / n)}


FLAG = reference(MODELS["flagship"], INDEX, RF)


def got_record(s, r, b, f, label="flagship, index, rf"):
    got = s.call("record", r, b, f)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got), f"`record({label})` should return a dict with the keys {KEYS}, but it returned {short(got)}.")
    return got


def faulty_geometric(returns, benchmark, risk_free):
    out = dict(record_ref(returns, benchmark, risk_free))
    out["annual_geometric"] = out["annual_arithmetic"]
    out["benchmark_annual_geometric"] = out["benchmark_annual_arithmetic"]
    return out


def faulty_active(returns, benchmark, risk_free):
    out = dict(record_ref(returns, benchmark, risk_free))
    out["active_arithmetic"] = out["total_return"] - out["benchmark_total_return"]
    return out


def record_ref(returns, benchmark, risk_free):
    return reference(returns, benchmark, risk_free)


def agree(s, keys, r=MODELS["flagship"], b=INDEX, f=RF, ref=FLAG, label="flagship, index, rf"):
    got = got_record(s, r, b, f, label)
    for key in keys:
        expect.close(got[key], ref[key], kind="numerical", what=f'record({label})["{key}"]')


@check("Compound: what a client experienced", concept="port.arithmetic_geometric",
       feedback="The compound return is the product of (1 + r) minus one over the dates all three series share; its "
       "annual form is (1 + R) ** (252 / n) - 1.")
def compound(s):
    agree(s, ["total_return", "benchmark_total_return", "annual_geometric", "benchmark_annual_geometric"])


@check("Arithmetic: what a regression decomposes", concept="port.arithmetic_geometric",
       feedback="The arithmetic annual return is the mean daily return times 252, and the active return the mean of the "
       "daily differences times 252: not the difference of the compound returns.")
def arithmetic(s):
    agree(s, ["annual_arithmetic", "benchmark_annual_arithmetic", "active_arithmetic"])


@check("Volatility and the Sharpe ratio with its standard error", concept="port.sharpe",
       feedback="Sample standard deviations (ddof=1) times sqrt(252); the Sharpe ratio on daily excess returns, and Lo's "
       "standard error sqrt((252 + S^2 / 2) / n).")
def risk(s):
    agree(s, ["volatility", "benchmark_volatility", "sharpe", "sharpe_se"])


@check("The active return's interval", category="numerical", concept="stat.block_bootstrap",
       feedback="Circular blocks of 21 days, 5,000 resamples of the daily active returns, the 5th and 95th percentiles of "
       "the resampled means times 252.")
def interval(s):
    got = s.call("active_interval", MODELS["flagship"], INDEX, 21, 5000, 0.90, rng=np.random.default_rng(20261280))
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`active_interval(...)` should return (low, high), but it returned {short(got)}.")
    expect.estimate(got[0], INTERVAL[0][0], INTERVAL[0][1] * 1.05, what="active_interval(...)[0]")
    expect.estimate(got[1], INTERVAL[1][0], INTERVAL[1][1] * 1.05, what="active_interval(...)[1]")


@check("Reproducible, from the rng it is given", category="quality", concept="stat.confidence_intervals",
       feedback="Every draw from the `rng` argument; no global random state.")
def reproducible(s):
    s.expect_reproducible("active_interval", MODELS["flagship"].iloc[:250], INDEX, 10, 300, 0.8)
    expect.true(not s.uses_global_random(within="active_interval"), "`active_interval` draws from global random state.")


@check("Your tests catch a compound return annualised arithmetically", category="quality", concept="se.unit_tests",
       feedback="Multiplying the mean by 252 is the arithmetic annual return. A test on a few days whose compound return "
       "you can work out by hand catches it.")
def tests_geometric(s):
    s.expect_tests_pass()
    s.expect_tests_catch("record", faulty_geometric, "annualises the compound return by multiplying the mean by 252")


@check("Your tests catch the wrong active return", category="quality", concept="se.unit_tests",
       feedback="The difference of two compound returns is not the arithmetic active return: +10% then -10% against a flat "
       "benchmark has an arithmetic active return of zero and a compound difference of -1%.")
def tests_active(s):
    s.expect_tests_catch("record", faulty_active, "reports the difference of the compound returns as the active return")


@check("Nothing passed in is changed", category="quality", concept="port.twr",
       feedback="Align into new objects; never drop rows of the caller's Series in place.")
def no_mutation(s):
    s.expect_no_mutation("record", MODELS["flagship"].copy(), INDEX.copy(), RF.copy())


@check("Hidden check", hidden=True, category="edge", concept="port.arithmetic_geometric",
       feedback="A hidden check passes another model whose record starts months later, with gaps in the benchmark. "
       "Every figure uses only the dates all three series share, and n counts them.")
def other_model(s):
    b = INDEX.drop(INDEX.index[[300, 301, 302]])
    ref = reference(MODELS["income"], b, RF)
    agree(s, ["annual_geometric", "active_arithmetic", "sharpe_se"], MODELS["income"], b, RF, ref, "income, index with gaps, rf")


@check("Hidden check", hidden=True, category="numerical", concept="stat.confidence_intervals",
       feedback="A hidden check asks for a 50% interval from the same draws as a 90% one: it must sit inside it.")
def levels(s):
    wide = s.call("active_interval", MODELS["flagship"], INDEX, 21, 2000, 0.90, rng=np.random.default_rng(5))
    narrow = s.call("active_interval", MODELS["flagship"], INDEX, 21, 2000, 0.50, rng=np.random.default_rng(5))
    expect.true(wide[0] < narrow[0] < narrow[1] < wide[1], "levels")
