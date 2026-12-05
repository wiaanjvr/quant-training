import numpy as np

from qcheck import check, expect, short


def grid(excess, vol, corr):
    """Independent: the Sharpe ratio on a fine grid of long-only weights."""
    w = np.linspace(0, 1, 200001)
    s12 = corr * vol[0] * vol[1]
    num = w * excess[0] + (1 - w) * excess[1]
    den = np.sqrt(w ** 2 * vol[0] ** 2 + (1 - w) ** 2 * vol[1] ** 2 + 2 * w * (1 - w) * s12)
    return float(w[np.argmax(num / den)])


def result(s, *args):
    got = s.call("two_fund_sharpe", *args)
    expect.true(isinstance(got, dict) and {"weight", "break_even"} <= set(got),
                f"`two_fund_sharpe{args}` should return a dict with \"weight\" and \"break_even\"; it returned {short(got)}.")
    return got


@check("Camille's client", concept="opt.max_sharpe",
       feedback="Scale Sigma^-1 times the excess returns to sum to one; the first entry is the equity fund's weight.")
def client(s):
    got = result(s, (0.04, 0.01), (0.15, 0.06), 0.2)
    expect.close(got["weight"], grid((0.04, 0.01), (0.15, 0.06), 0.2), tol=1e-5, what="two_fund_sharpe(...)['weight']")


@check("The break-even", concept="opt.input_sensitivity",
       feedback="The first weight is proportional to s2^2 e1 - s12 e2, so it reaches zero at e1 = corr (s1 / s2) e2.")
def break_even(s):
    for args in (((0.04, 0.01), (0.15, 0.06), 0.2), ((0.05, 0.02), (0.18, 0.05), 0.5)):
        got = result(s, *args)
        (e1, e2), (s1, s2), r = args
        expect.close(got["break_even"], r * s1 / s2 * e2, kind="numerical", what=f"two_fund_sharpe{args}['break_even']")
        below = result(s, (r * s1 / s2 * e2 * 0.99, e2), (s1, s2), r)
        expect.close(below["weight"], 0.0, tol=1e-9, what=f"the weight just below the break-even for {args}")


@check("A fund the tangency would short", category="edge", concept="opt.max_sharpe",
       feedback="Long-only: when the unconstrained tangency gives the first fund a negative weight, the best allowed mix holds none of it.")
def short_side(s):
    got = result(s, (0.01, 0.03), (0.20, 0.05), 0.6)
    expect.close(got["weight"], grid((0.01, 0.03), (0.20, 0.05), 0.6), tol=1e-5, what="two_fund_sharpe((0.01, 0.03), (0.20, 0.05), 0.6)['weight']")
