import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

NAMES = ("Financials", "Technology", "Energy", "Real Estate", "Utilities")
W = np.array([0.25, 0.25, 0.20, 0.15, 0.15])
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
SECURITIES = pd.read_csv("securities.csv")
BEAR = pd.read_parquet("bear_prices.parquet")
CALM = pd.read_parquet("calm_bull_prices.parquet")
HIGH = pd.read_parquet("high_volatility_prices.parquet")
FIELDS = {"var99": "number", "es99": "number", "breaches_bear": "number", "expected_bear": "number", "lr_bear": "number",
          "p_bear": "number", "breaches_bear_historical": "number", "breaches_calm_bull": "number",
          "model_passes_bear": "bool", "verdict": "text"}
VAR_200K, VAR_SD = 0.024426, 1.54e-4      # the committee's model at 200,000 draws, over 400 seeds (as Part 2,
ES_200K, ES_SD = 0.032918, 3.46e-4        # b5_b1_figures.py check_references)


def book(prices):
    """Independent route: sector averages by groupby on the long table, then the weights."""
    sector = SECURITIES.set_index("ticker")["sector"]
    wide = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    r = wide.pct_change().iloc[1:]
    by = r.T.groupby(sector).mean().T
    return pd.Series(by[list(NAMES)].to_numpy() @ W, index=by.index)


def kupiec(losses, var, level=0.99):
    losses = np.asarray(losses, dtype=float)
    n, x, p = len(losses), int(np.count_nonzero(losses > var)), 1 - level
    ll0 = stats.binom.logpmf(x, n, p)                       # the binomial coefficient cancels in the ratio
    ll1 = stats.binom.logpmf(x, n, x / n) if x > 0 else 0.0  # with no breaches the fitted probability is 0
    lr = -2 * (ll0 - ll1)
    return {"breaches": x, "expected": n * p, "lr": lr, "p_value": stats.chi2.sf(lr, 1)}


def tested(s, losses, var, label):
    got = s.call("kupiec", losses, var)
    expect.true(isinstance(got, dict) and {"breaches", "expected", "lr", "p_value"} <= set(got),
                f"`kupiec({label})` should return a dict with \"breaches\", \"expected\", \"lr\" and \"p_value\", but it returned {short(got)}.")
    return got


def agree(got, want, label):
    expect.equal(int(got["breaches"]), want["breaches"], what=f'kupiec({label})["breaches"]')
    expect.close(got["expected"], want["expected"], kind="closed_form", what=f'kupiec({label})["expected"]')
    expect.close(got["lr"], want["lr"], rel=1e-9, tol=1e-9, what=f'kupiec({label})["lr"]')
    # An absolute 1e-12 as well: 1 - chi2.cdf(lr, 1) is a sound p-value that loses digits below about 1e-15.
    expect.close(got["p_value"], want["p_value"], rel=1e-6, tol=1e-12, what=f'kupiec({label})["p_value"]')


def series_of(s, prices, label):
    got = s.call("book_returns", prices, SECURITIES)
    expect.true(isinstance(got, pd.Series), f"`book_returns({label}, securities)` should return a Series, but it returned {short(got)}.")
    want = book(prices)
    expect.equal(len(got), len(want), what=f"len(book_returns({label}, securities))")
    expect.true(np.allclose(got.sort_index().to_numpy(float), want.to_numpy(), rtol=1e-10, atol=1e-14),
                f"`book_returns({label}, securities)` should be the weighted average of the five sleeves' daily returns.")
    return got


@check("The book from the firm's prices and from an environment", concept="stat.copulas",
       feedback="Pivot the closes by date and ticker, take daily simple returns, average each sector's six shares, and "
       "weight the five sleeves 0.25, 0.25, 0.20, 0.15 and 0.15, the same way for any table of closes.")
def books(s):
    series_of(s, PRICES, "prices")
    series_of(s, BEAR, "bear prices")


@check("Kupiec's test by hand", concept="stat.model_comparison",
       feedback="x breaches in n days, p = 1 - level: LR = -2[(n - x) log(1 - p) + x log p - (n - x) log(1 - x/n) - x log(x/n)], "
       "compared with a chi-square on one degree of freedom. A breach is a loss strictly greater than the value at risk.")
def by_hand(s):
    losses = np.r_[np.full(95, 0.005), [0.03, 0.04, 0.05, 0.02, 0.02]]
    got = tested(s, losses, 0.02, "100 losses, three above 0.02 and two equal to it, var=0.02")
    agree(got, kupiec(losses, 0.02), "100 losses, var=0.02")


@check("No breaches at all", category="edge", concept="stat.model_comparison",
       feedback="With no breaches the term x log(x / n) is zero (the limit as x falls to zero), and the test still has a "
       "finite likelihood ratio: too few breaches also count against a value at risk.")
def no_breaches(s):
    losses = np.full(500, 0.001)
    agree(tested(s, losses, 0.05, "500 small losses, var=0.05"), kupiec(losses, 0.05), "500 small losses, var=0.05")


@check("FINDINGS: the model out of sample", concept="stat.tail_dependence",
       feedback="The model's figures come from Part 2's code with 200,000 draws and the stated seed; every count on an "
       "environment uses that value at risk, unchanged, on minus the environment book's returns.")
def findings(s):
    found = s.findings(FIELDS)
    expect.estimate(found["var99"], VAR_200K, VAR_SD, what='FINDINGS["var99"]')
    expect.estimate(found["es99"], ES_200K, ES_SD, what='FINDINGS["es99"]')
    var = float(found["var99"])
    want = kupiec(-book(BEAR).to_numpy(), var)
    expect.equal(int(found["breaches_bear"]), want["breaches"], what='FINDINGS["breaches_bear"]')
    expect.close(found["expected_bear"], want["expected"], kind="closed_form", what='FINDINGS["expected_bear"]')
    expect.close(found["lr_bear"], want["lr"], rel=1e-9, what='FINDINGS["lr_bear"]')
    expect.close(found["p_bear"], want["p_value"], rel=1e-6, tol=1e-12, what='FINDINGS["p_bear"]')
    historical = -np.quantile(book(PRICES).to_numpy(), 0.01)
    expect.equal(int(found["breaches_bear_historical"]), kupiec(-book(BEAR).to_numpy(), historical)["breaches"], what='FINDINGS["breaches_bear_historical"]')
    expect.equal(int(found["breaches_calm_bull"]), kupiec(-book(CALM).to_numpy(), var)["breaches"], what='FINDINGS["breaches_calm_bull"]')
    expect.true(bool(found["model_passes_bear"]) == bool(want["p_value"] >= 0.05),
                '`FINDINGS["model_passes_bear"]` should say whether Kupiec\'s p-value on the bear environment is at least 0.05.')


@check("The report: four sections", concept="stat.monte_carlo_design",
       feedback="Write report.md from your code with headings Model, Validation, Results and Limitations, each with at "
       "least 30 words.")
def report_sections(s):
    s.report(["Model", "Validation", "Results", "Limitations"], min_words=30)


@check("The report states the figures as computed", concept="stat.peaks_over_threshold",
       feedback="Write each figure from the computed value with an f-string: the value at risk and expected shortfall "
       "(as decimals or percentages), the bear environment's breaches, the breaches expected there, and Kupiec's statistic.")
def report_figures(s):
    found = s.findings(FIELDS)
    s.expect_figures_reported({"the value at risk": found["var99"], "the expected shortfall": found["es99"],
                               "the bear environment's breaches": found["breaches_bear"],
                               "the breaches expected there": found["expected_bear"],
                               "Kupiec's statistic": found["lr_bear"]})


@check("Nothing passed in is changed", category="quality", concept="se.reproducibility",
       feedback="Pivot and compute into new frames; never add columns to, or sort, the caller's prices.")
def no_mutation(s):
    s.expect_no_mutation("book_returns", PRICES.copy(), SECURITIES.copy())
    s.expect_no_mutation("kupiec", np.linspace(-0.01, 0.03, 50), 0.02)


@check("Hidden check", hidden=True, category="correctness", concept="stat.tail_dependence",
       feedback="On another environment the model never saw, the book or its breach count was wrong. Build the book the "
       "same way from any table of closes, and count losses strictly above the unchanged value at risk.")
def other_environment(s):
    found = s.findings(FIELDS)
    got = series_of(s, HIGH, "an environment the model never saw")
    agree(tested(s, -got.to_numpy(float), float(found["var99"]), "a hidden environment, the model's value at risk"),
          kupiec(-book(HIGH).to_numpy(), float(found["var99"])), "a hidden environment")


@check("Hidden check", hidden=True, category="edge", concept="stat.model_comparison",
       feedback="A hidden case passes the losses as a pandas Series and a value at risk equal to several of the losses "
       "exactly: those days are not breaches.")
def ties(s):
    losses = pd.Series(np.r_[np.full(20, 0.03), np.linspace(-0.02, 0.029, 380)])
    agree(tested(s, losses, 0.03, "a Series with losses equal to the value at risk"), kupiec(losses.to_numpy(), 0.03), "a hidden Series")


@check("Hidden check", hidden=True, category="edge", concept="stat.model_comparison",
       feedback="If every day breaches, the unrestricted likelihood puts its breach probability at one. The "
       "(n - x) log(1 - x/n) term is zero by limit, not NaN.")
def all_breach(s):
    losses = np.full(250, 0.08)
    agree(tested(s, losses, 0.02, "250 breaches out of 250"), kupiec(losses, 0.02), "250 breaches out of 250")
