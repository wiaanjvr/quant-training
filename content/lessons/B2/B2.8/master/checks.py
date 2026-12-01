import csv
import math

import numpy as np

from qcheck import check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
W = np.array([0.40, 0.15, 0.35, 0.10])


def load():
    navs = {}
    with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            if r["fund_id"] in FUNDS:
                navs.setdefault(r["fund_id"], []).append((r["date"], float(r["nav"])))
    cols = []
    for fund in FUNDS:
        values = [v for _, v in sorted(navs[fund])]
        cols.append([b / a - 1 for a, b in zip(values[:-1], values[1:])])
    return np.array(cols).T


R = load()


def ref_growth(x):
    return 252 * np.array([sum(math.log1p(v) for v in col) / len(col) for col in np.atleast_2d(np.asarray(x).T)])


def ref_div(w, r):
    return float(ref_growth(r @ w)[0] - w @ ref_growth(r))


def ref_estimate(w, r):
    return float(0.5 * 252 * (w @ r.var(axis=0, ddof=1) - (r @ w).var(ddof=1)))


@check(
    "log_growth: one fund and four",
    concept="fin.compounding",
    feedback="252 times the mean of ln(1 + r) over the days, with `np.log1p`. A 2-D array of returns gives one growth "
    "rate per column; a 1-D array gives a single number.",
)
def growth(s):
    got = s.call("log_growth", R.copy())
    want = ref_growth(R)
    expect.true(isinstance(got, np.ndarray) and got.shape == (4,), f"`log_growth(R)` should be an array of four growth rates, but it is {short(got)}.")
    for i, fund in enumerate(FUNDS):
        expect.close(float(got[i]), float(want[i]), kind="closed_form", what=f"log_growth(R)[{i}] ({fund})")
    expect.close(float(s.call("log_growth", R[:, 0].copy())), float(want[0]), kind="closed_form", what="log_growth(R[:, 0])")


@check(
    "portfolio_returns and volatility_drag",
    concept="calc.jensen",
    feedback="A portfolio rebalanced daily earns the weighted sum of its funds' returns each day. The drag is 252 times the "
    "mean simple return less the log growth: positive for every fund, and close to half its annualised variance.",
)
def drag(s):
    got = s.call("portfolio_returns", W.copy(), R.copy())
    expect.true(isinstance(got, np.ndarray) and got.shape == (len(R),), f"`portfolio_returns(WEIGHTS, R)` should have one return per day, but it is {short(got)}.")
    expect.close(float(got[100]), float(R[100] @ W), kind="closed_form", what="portfolio_returns(WEIGHTS, R)[100]")
    drags = s.call("volatility_drag", R.copy())
    want = 252 * R.mean(axis=0) - ref_growth(R)
    for i in range(4):
        expect.close(float(drags[i]), float(want[i]), kind="closed_form", what=f"volatility_drag(R)[{i}]")


@check(
    "diversification_return and its estimate for the flagship",
    concept="calc.jensen",
    feedback="The exact figure is the portfolio's log growth less the weighted average of the funds' log growths. The "
    "estimate is half of 252 times (sum of w_i s_i^2 less s_p^2), with sample variances (ddof=1). For the flagship both "
    "are about 0.57% a year.",
)
def flagship(s):
    expect.close(s.call("diversification_return", W.copy(), R.copy()), ref_div(W, R), kind="closed_form", what="diversification_return(WEIGHTS, R)")
    expect.close(s.call("diversification_estimate", W.copy(), R.copy()), ref_estimate(W, R), kind="closed_form", what="diversification_estimate(WEIGHTS, R)")


@check(
    "FLAGSHIP_DIVERSIFICATION, FLAGSHIP_ESTIMATE and DRAG",
    concept="calc.convexity_tests",
    feedback="Build R from the net asset values in the order of FUNDS, from the second date on, and apply your functions "
    "to the flagship's weights. DRAG maps each fund to its volatility drag.",
)
def constants(s):
    expect.close(float(s.var("FLAGSHIP_DIVERSIFICATION")), ref_div(W, R), kind="closed_form", what="FLAGSHIP_DIVERSIFICATION")
    expect.close(float(s.var("FLAGSHIP_ESTIMATE")), ref_estimate(W, R), kind="closed_form", what="FLAGSHIP_ESTIMATE")
    found = s.var("DRAG")
    expect.true(isinstance(found, dict) and sorted(found) == sorted(FUNDS), f"`DRAG` should be a dict with the keys {FUNDS}, but it is {short(found)}.")
    want = 252 * R.mean(axis=0) - ref_growth(R)
    for i, fund in enumerate(FUNDS):
        expect.close(float(found[fund]), float(want[i]), kind="closed_form", what=f"DRAG['{fund}']")


@check(
    "The second-order estimate is close to the exact figure",
    category="numerical",
    concept="calc.taylor",
    feedback="ln(1 + r) is about r - r^2/2 for daily returns of a percent or so, so the exact gap and its variance "
    "estimate should agree to within a few thousandths of a percentage point a year. A larger difference means one of "
    "them is annualised or averaged differently.",
)
def estimate_close(s):
    exact = s.call("diversification_return", W.copy(), R.copy())
    estimate = s.call("diversification_estimate", W.copy(), R.copy())
    expect.true(abs(exact - estimate) < 5e-5, f"The exact figure is {exact:.6f} and your estimate {estimate:.6f}.")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="fin.portfolio_weights",
    feedback="Compute with new arrays; do not write into the weights or the returns.",
)
def untouched(s):
    s.expect_no_mutation("diversification_return", W.copy(), R.copy())
    s.expect_no_mutation("diversification_estimate", W.copy(), R.copy())


@check(
    "Hidden check",
    hidden=True,
    concept="calc.convex_sets_functions",
    feedback="A hidden case tries many long-only mixtures of the funds. For each, the rebalanced portfolio's log growth is "
    "at least the weighted average of the funds', by Jensen's inequality for the concave logarithm; and a portfolio "
    "of a single fund has a diversification return of exactly zero.",
)
def long_only(s):
    rng = np.random.default_rng(20261201)
    for _ in range(6):
        w = rng.dirichlet(np.ones(4))
        got = s.call("diversification_return", w.copy(), R.copy())
        expect.close(got, ref_div(w, R), kind="closed_form", what="diversification_return(a long-only mixture, R)")
        expect.true(got >= 0, "A long-only mixture has a negative diversification return.")
    expect.close(s.call("diversification_return", np.array([0.0, 0.0, 1.0, 0.0]), R.copy()), 0.0, tol=1e-12,
                 what="diversification_return(one fund only, R)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.jensen",
    feedback="A hidden case holds a short position. The weights are then not a mixture, Jensen's inequality no longer "
    "applies, and the result can be negative. Report it as it is: do not clip it at zero or take its absolute value.",
)
def short_position(s):
    w = np.array([1.3, 0.0, -0.3, 0.0])
    expect.close(s.call("diversification_return", w.copy(), R.copy()), ref_div(w, R), kind="closed_form", what="diversification_return(with a short position, R)")
    expect.close(s.call("diversification_estimate", w.copy(), R.copy()), ref_estimate(w, R), kind="closed_form", what="diversification_estimate(with a short position, R)")
