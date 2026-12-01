import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

KEYS = {"covariance", "lowers_risk", "best_share", "bad_day_mean"}


def load():
    closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").sort_index()
    return closes.pct_change().iloc[1:]


R = load()
BOOK = pd.read_csv("okafor_usd_book.csv")
W = {t: v / BOOK["market_value_usd"].sum() for t, v in zip(BOOK["ticker"], BOOK["market_value_usd"])}


def book_series(weights, returns):
    """The portfolio's daily returns built directly, one weighted column at a time."""
    p = np.zeros(len(returns))
    for t, w in weights.items():
        p = p + w * returns[t].to_numpy()
    return p


def matrix_equal_weight(returns, n):
    """Checks may use matrices: average variance and average off-diagonal covariance from the covariance matrix."""
    c = np.cov(returns.to_numpy(), rowvar=False)
    k = c.shape[0]
    v = np.trace(c) / k
    off = (c.sum() - np.trace(c)) / (k * (k - 1))
    return math.sqrt(252 * (v / n + (1 - 1 / n) * off))


def effect_ref(weights, returns, candidate):
    p = book_series(weights, returns)
    y = returns[candidate].to_numpy()
    c = np.cov(p, y)
    best = (c[0, 0] - c[0, 1]) / (c[0, 0] + c[1, 1] - 2 * c[0, 1])
    return {"covariance": c[0, 1], "lowers_risk": bool(c[0, 1] < c[0, 0]), "best_share": best,
            "bad_day_mean": float(y[p <= np.quantile(p, 0.05)].mean())}


def effect(s, weights, returns, candidate, what):
    got = s.call("candidate_effect", weights, returns, candidate)
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`{what}` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    return got


@check("weights: each holding's share of the account's value", concept="fin.portfolio_weights",
       feedback="A holding's weight is its market value over the account's total, so the ten weights add up to 1. Build "
       "`weights` as a dict from ticker to weight.")
def book_weights(s):
    got = s.var("weights")
    expect.true(isinstance(got, dict) and set(got) == set(W), f"`weights` should be a dict with the book's ten tickers as keys, but it is {short(got)}.")
    for ticker, want in W.items():
        expect.close(float(got[ticker]), want, kind="closed_form", what=f'weights["{ticker}"]')


@check("The book's variance from its parts equals the variance of its daily returns", concept="prob.sum_variance",
       feedback="Sum w_i w_j Cov(R_i, R_j) over every ordered pair i, j, including i = j, where the covariance is the "
       "variance. With ddof=1 throughout, the result equals the sample variance of the book's daily returns exactly.")
def book_variance(s):
    expect.close(s.call("portfolio_variance", W, R), float(np.var(book_series(W, R), ddof=1)), kind="closed_form",
                 what="portfolio_variance(weights, returns)")


@check("Any weights, including a single holding", category="edge", concept="prob.sum_variance",
       feedback="The double sum holds for any weights, not only ones that add up to 1: a single holding with weight 1 "
       "gives its own variance, and a weight of 2 multiplies the variance by 4.")
def any_weights(s):
    expect.close(s.call("portfolio_variance", {"KMP": 1.0}, R), float(R["KMP"].var()), kind="closed_form", what='portfolio_variance({"KMP": 1.0}, returns)')
    expect.close(s.call("portfolio_variance", {"KMP": 2.0}, R), 4 * float(R["KMP"].var()), kind="closed_form", what='portfolio_variance({"KMP": 2.0}, returns)')
    part = {"ELB": 0.3, "OKG": 0.2}
    expect.close(s.call("portfolio_variance", part, R), float(np.var(book_series(part, R), ddof=1)), kind="closed_form",
                 what='portfolio_variance({"ELB": 0.3, "OKG": 0.2}, returns)')


@check("Equal weighting: 28.8% for one name, 16.0% for ten, 14.2% for sixty", concept="prob.covariance",
       feedback="Average the 60 variances, and the covariances over the 1,770 pairs of different names. The variance of "
       "an equally weighted portfolio of n names is v/n + (1 - 1/n) c; annualise its square root with sqrt(252).")
def equal(s):
    for n in (1, 10, 60):
        expect.close(s.call("equal_weight_vol", R, n), matrix_equal_weight(R, n), kind="closed_form", what=f"equal_weight_vol(returns, {n})")


@check("At n equal to the number of names, it is the equally weighted portfolio itself", category="numerical",
       concept="prob.sum_variance",
       feedback="With every name included at weight 1/n, the formula must give exactly the volatility of the equally "
       "weighted portfolio's daily returns. If it does not, an average is taken over the wrong pairs.")
def identity(s):
    cols = R[["ABE", "EMW", "BMH", "ELB", "GRB", "TRS"]]
    want = float(np.std(cols.to_numpy().mean(axis=1), ddof=1) * math.sqrt(252))
    expect.close(s.call("equal_weight_vol", cols, 6), want, kind="closed_form", what="equal_weight_vol(six columns, 6)")


@check("Abbey Estates: more volatile than the book, and it would calm it", concept="prob.covariance",
       feedback="Cov(P, Y) is the sum over the holdings of w_i Cov(R_i, Y). A small slice of Y, bought with a slice of the "
       "book, lowers the variance exactly when Cov(P, Y) < Var(P), whatever Y's own volatility.")
def abbey(s):
    want = effect_ref(W, R, "ABE")
    got = effect(s, W, R, "ABE", 'candidate_effect(weights, returns, "ABE")')
    expect.close(got["covariance"], want["covariance"], kind="closed_form", what='candidate_effect(weights, returns, "ABE")["covariance"]')
    expect.equal(got["lowers_risk"], True, what='candidate_effect(weights, returns, "ABE")["lowers_risk"]')
    expect.close(got["best_share"], want["best_share"], kind="closed_form", what='candidate_effect(weights, returns, "ABE")["best_share"]')


@check("More Elmstead would raise the book's risk", concept="prob.sum_variance",
       feedback="Elmstead is already a fifth of the book, and its covariance with the book exceeds the book's variance, "
       "so moving towards it raises the variance: the best share is below zero, which means holding less of it.")
def elmstead(s):
    want = effect_ref(W, R, "ELB")
    got = effect(s, W, R, "ELB", 'candidate_effect(weights, returns, "ELB")')
    expect.equal(got["lowers_risk"], False, what='candidate_effect(weights, returns, "ELB")["lowers_risk"]')
    expect.close(got["best_share"], want["best_share"], kind="closed_form", what='candidate_effect(weights, returns, "ELB")["best_share"]')


@check("Each candidate on the book's worst 5% of days", concept="prob.conditional_distributions",
       feedback="Condition on the book: mark the days when the book's return is at or below its 5% quantile "
       "(`np.quantile`, default method), then average the candidate's return on those days.")
def bad_days(s):
    for t in ("ABE", "EMW", "BMH", "ELB"):
        got = effect(s, W, R, t, f'candidate_effect(weights, returns, "{t}")')
        expect.close(got["bad_day_mean"], effect_ref(W, R, t)["bad_day_mean"], kind="closed_form",
                     what=f'candidate_effect(weights, returns, "{t}")["bad_day_mean"]')


@check("Hidden check", hidden=True, category="numerical", concept="prob.joint",
       feedback="A hidden case uses another book, with weights that do not add up to 1 and tickers in another order, and "
       "a returns table whose columns are shuffled. Look up every series by its ticker, and use the weights you are given.")
def other_book(s):
    shuffled = R[list(reversed(R.columns))]
    weights = {"TRS": 0.25, "CGP": 0.15, "JNF": 0.35, "SLH": 0.1}
    expect.close(s.call("portfolio_variance", weights, shuffled), float(np.var(book_series(weights, R), ddof=1)), kind="closed_form",
                 what="another book")
    want = effect_ref(weights, R, "HVU")
    got = effect(s, weights, shuffled, "HVU", "another book")
    for key in ("covariance", "best_share", "bad_day_mean"):
        expect.close(got[key], want[key], kind="closed_form", what=f"another book, {key}")
    expect.equal(got["lowers_risk"], want["lowers_risk"], what="another book, lowers_risk")


@check("Hidden check", hidden=True, category="quality", concept="prob.covariance",
       feedback="The functions must leave the weights and the returns they are given unchanged: build the book's series "
       "as a new object rather than adding a column to the returns table.")
def no_mutation(s):
    s.expect_no_mutation("candidate_effect", dict(W), R.copy(), "EMW")
    s.expect_no_mutation("portfolio_variance", dict(W), R.copy())
