import math
import time

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_nav = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
_y = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"]
EX = _nav.pct_change().iloc[1:].sub(_y.reindex(_nav.index[1:]) / 252, axis=0)
TRIALS, ALPHA = 400, 0.05
FIELDS = {"sharpe_wexcombe": "number", "sharpe_linden": "number", "difference": "number", "p_value": "number",
          "verdict": ("Wexcombe", "Linden", "cannot tell"), "years_needed": "number", "recommendation": "text"}


def annual_sharpe(x):
    x = np.asarray(x, dtype=float)
    return x.mean() / x.std(ddof=1) * math.sqrt(252)


def pairs(n, s_a, s_b, rho, vol_a, vol_b, seed, nu=5):
    """TRIALS pairs of managers' daily excess returns: bivariate t(nu) with correlation rho and true annual Sharpe
    ratios s_a and s_b."""
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((TRIALS, n, 2))
    z[:, :, 1] = rho * z[:, :, 0] + math.sqrt(1 - rho**2) * z[:, :, 1]
    x = z / np.sqrt(rng.chisquare(nu, (TRIALS, n, 1)) / nu) / math.sqrt(nu / (nu - 2))
    da, db = vol_a / math.sqrt(252), vol_b / math.sqrt(252)
    return s_a / math.sqrt(252) * da + da * x[:, :, 0], s_b / math.sqrt(252) * db + db * x[:, :, 1]


def result(s, a, b, label):
    got = s.call("sharpe_difference", a, b)
    expect.true(isinstance(got, dict) and {"difference", "p_value"} <= set(got),
                f"`sharpe_difference({label})` should return a dict with 'difference' and 'p_value'; it returned {short(got)}.")
    p = float(got["p_value"])
    expect.true(0 <= p <= 1, f"`sharpe_difference({label})['p_value']` should be a probability, but it is {p}.")
    return got


def rejection_rate(s, args, seed):
    a, b = pairs(756, *args, seed=seed)
    fn = s.fn("sharpe_difference")
    hits = 0
    for k in range(TRIALS):
        try:
            hits += float(fn(a[k], b[k])["p_value"]) < ALPHA
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`sharpe_difference` raised {type(exc).__name__} on simulated managers: {exc}")
    return hits / TRIALS


def at_most_alpha(rate, what):
    limit = ALPHA + 4 * math.sqrt(ALPHA * (1 - ALPHA) / TRIALS)
    expect.true(rate <= limit, f"{what}: the test rejected equal Sharpe ratios in {rate:.1%} of {TRIALS} simulated pairs, "
                f"more than the 5% it promises (allowing for simulation error, at most {limit:.1%}).")


@check("Wexcombe against Linden", concept="port.sharpe",
       feedback="The difference is Wexcombe's annual Sharpe ratio minus Linden's, on excess returns over the same date's "
       "yield / 252. FINDINGS must carry your function's figures; a two-sided test of equal Sharpe ratios on these "
       "records gives a p-value close to one.")
def managers(s):
    got = result(s, EX["wexcombe"], EX["linden"], "wexcombe_excess, linden_excess")
    expect.close(float(got["difference"]), annual_sharpe(EX["wexcombe"]) - annual_sharpe(EX["linden"]), rel=1e-9,
                 what="sharpe_difference(wexcombe_excess, linden_excess)['difference']")
    expect.true(0.6 <= float(got["p_value"]) <= 1.0, f"`sharpe_difference(wexcombe_excess, linden_excess)` gave p = "
                f"{float(got['p_value']):.3f}; a difference of 0.03 against a standard error near 0.3 gives a p-value near 0.9.")
    found = s.findings(FIELDS)
    expect.close(found["sharpe_wexcombe"], annual_sharpe(EX["wexcombe"]), rel=1e-9, what='FINDINGS["sharpe_wexcombe"]')
    expect.close(found["sharpe_linden"], annual_sharpe(EX["linden"]), rel=1e-9, what='FINDINGS["sharpe_linden"]')
    expect.close(found["p_value"], float(got["p_value"]), tol=0.02, what='FINDINGS["p_value"]')


@check("The verdict and the years needed follow from the test", concept="port.sharpe",
       feedback="A p-value far above 0.05 supports neither manager. The standard error of the difference shrinks with the "
       "square root of the years, so the years needed are the years observed times (1.96 x SE / difference)^2: of the "
       "order of a thousand here.")
def verdict(s):
    found = s.findings(FIELDS)
    expect.true(found["verdict"] == "cannot tell", 'FINDINGS["verdict"]: does a p-value near 0.9 favour either manager?')
    expect.true(700 <= float(found["years_needed"]) <= 1700,
                f'FINDINGS["years_needed"] is {float(found["years_needed"]):,.0f}; with a difference of 0.03 and a standard '
                "error near 0.3 from 3.1 years, it should be roughly a thousand years.")


@check("Swapping the managers negates the difference and keeps the p-value", category="edge", concept="port.sharpe",
       feedback="A two-sided test asks whether the Sharpe ratios differ, not which is larger: sharpe_difference(b, a) must "
       "give minus the difference and the same p-value.")
def symmetric(s):
    one = result(s, EX["wexcombe"], EX["linden"], "wexcombe, linden")
    two = result(s, EX["linden"], EX["wexcombe"], "linden, wexcombe")
    expect.close(float(two["difference"]), -float(one["difference"]), rel=1e-9, what="sharpe_difference(linden, wexcombe)['difference']")
    expect.close(float(two["p_value"]), float(one["p_value"]), tol=0.03, what="sharpe_difference(linden, wexcombe)['p_value']")


@check("An obvious difference; lists accepted; quick enough", category="efficiency", concept="stat.confidence_intervals",
       feedback="Two managers whose Sharpe ratios differ by several standard errors need a p-value near zero. Accept "
       "lists as well as Series, change nothing, and keep each call well under a fiftieth of a second: it will be "
       "called hundreds of times.")
def obvious(s):
    a, b = pairs(756, 2.5, 0.0, 0.8, 0.15, 0.15, seed=20270113)
    got = result(s, list(a[0]), list(b[0]), "list_a, list_b")
    expect.true(float(got["p_value"]) < 0.001, f"Two managers 2.5 Sharpe points apart got p = {float(got['p_value']):.4f}.")
    s.expect_no_mutation("sharpe_difference", list(a[1]), list(b[1]))
    seconds = s.seconds("sharpe_difference", a[2], b[2])
    expect.true(seconds < 0.02, f"One call took {seconds:.3f} s; it should take well under 0.02 s.")


@check("Hidden check", hidden=True, category="numerical", concept="port.sharpe",
       feedback="Hundreds of hidden pairs of managers with equal true Sharpe ratios, highly correlated and fat-tailed. "
       "Your test rejected far more often than 5%: its standard error for the difference is too small.")
def size_correlated(s):
    at_most_alpha(rejection_rate(s, (0.5, 0.5, 0.85, 0.15, 0.15), 20270114), "Correlated managers, equal Sharpe ratios")


@check("Hidden check", hidden=True, category="numerical", concept="port.sharpe",
       feedback="Hidden pairs with equal true Sharpe ratios but very different volatilities. Your test rejected more often "
       "than 5%: compare Sharpe ratios, which do not depend on volatility, with a standard error that allows for the "
       "estimation of both.")
def size_volatility(s):
    at_most_alpha(rejection_rate(s, (0.3, 0.3, 0.5, 0.25, 0.08), 20270115), "Managers with different volatilities")


@check("Hidden check", hidden=True, category="numerical", concept="port.information_ratio",
       feedback="Hidden pairs of correlated managers whose true Sharpe ratios differ by a large amount, sometimes one way "
       "and sometimes the other. Your test missed most of them: a test that treats correlated managers as independent "
       "overstates the uncertainty of their difference, because it ignores the luck they share.")
def power(s):
    for args, seed in (((1.6, 0.4, 0.85, 0.15, 0.15), 20270116), ((0.4, 1.6, 0.85, 0.15, 0.15), 20270117)):
        rate = rejection_rate(s, args, seed)
        expect.true(rate >= 0.75, f"With a true difference of {args[0] - args[1]:+.1f}, the test rejected in only {rate:.0%} "
                    "of simulated pairs.")
