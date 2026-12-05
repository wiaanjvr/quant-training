import numpy as np

from qcheck import check, expect, short

RETURNS = [0.0099, -0.0163, -0.0088, 0.0147, -0.0189, 0.0181, 0.0518, -0.0363, -0.0021, -0.0310, -0.0420, 0.0120,
           -0.0380, -0.0270, 0.0098, -0.0111, 0.0167, 0.0089, 0.0102, 0.0159, 0.0201, 0.0004, 0.0224, -0.0042]


def reference(returns):
    growth = np.cumprod(1 + np.array(returns))
    peak = np.maximum.accumulate(np.r_[1.0, growth])[1:]
    windows = [np.prod(1 + np.array(returns[i:i + 12])) - 1 for i in range(len(returns) - 11)]
    return {"max_drawdown": float(min((growth / peak - 1).min(), 0.0)), "worst_12m": float(min(windows))}


def result(s, returns, label):
    got = s.call("worst_year", returns)
    expect.true(isinstance(got, dict) and set(got) == {"max_drawdown", "worst_12m"},
                f'`worst_year({label})` should return a dict with the keys "max_drawdown" and "worst_12m", but it returned {short(got)}.')
    return got


@check("The fund's deepest drawdown", concept="port.factor_crowding",
       feedback="Track the growth of 1 and its running peak; the drawdown is the most negative value over peak minus one.")
def drawdown(s):
    expect.close(result(s, RETURNS, "returns")["max_drawdown"], reference(RETURNS)["max_drawdown"], kind="closed_form",
                 what='worst_year(returns)["max_drawdown"]')


@check("The fund's worst twelve months", concept="port.low_vol_factor",
       feedback="Compound every run of 12 consecutive monthly returns, (1 + r1)(1 + r2)...(1 + r12) - 1, and take the lowest.")
def worst12(s):
    expect.close(result(s, RETURNS, "returns")["worst_12m"], reference(RETURNS)["worst_12m"], kind="closed_form",
                 what='worst_year(returns)["worst_12m"]')


@check("A loss in the first month is a drawdown", category="edge", concept="port.factor_crowding",
       feedback="The running peak starts at the 1 invested before the first month: a fund that loses at once is in "
       "drawdown from its first month.")
def first_month(s):
    returns = [-0.05, -0.04, 0.01, 0.005, 0.01, 0.0, 0.005, 0.01, 0.005, 0.0, 0.01, 0.005]
    expect.close(result(s, returns, "returns that start with two losses")["max_drawdown"], reference(returns)["max_drawdown"],
                 kind="closed_form", what='worst_year(returns that start with two losses)["max_drawdown"]')
