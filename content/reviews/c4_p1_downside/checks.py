import numpy as np

from qcheck import check, expect, short

A = [0.031, -0.024, 0.018, 0.042, -0.035, 0.012, 0.027, -0.019, 0.008, 0.036, -0.028, 0.015, 0.022, -0.031, 0.029, 0.004,
     -0.012, 0.033, -0.026, 0.019, 0.011, -0.017, 0.025, 0.003]
B = [0.018, 0.014, 0.021, 0.016, -0.071, 0.019, 0.013, 0.017, 0.022, 0.015, 0.012, -0.064, 0.020, 0.016, 0.018, 0.014,
     0.019, 0.017, -0.058, 0.021, 0.015, 0.013, 0.018, 0.016]


def reference(x, ppy):
    x = np.array(x)
    return {"sharpe": x.mean() / x.std(ddof=1) * np.sqrt(ppy),
            "sortino": x.mean() / np.sqrt(np.mean(np.minimum(x, 0) ** 2)) * np.sqrt(ppy)}


def result(s, x, label):
    got = s.call("sharpe_and_sortino", x, 12)
    expect.true(isinstance(got, dict) and set(got) == {"sharpe", "sortino"},
                f'`sharpe_and_sortino({label}, 12)` should return a dict with "sharpe" and "sortino", but it returned {short(got)}.')
    return got


@check("The Sharpe ratios", concept="port.sharpe",
       feedback="The mean excess return over its sample standard deviation (ddof=1), times the square root of 12.")
def sharpes(s):
    for label, x in (("manager_a", A), ("manager_b", B)):
        expect.close(result(s, x, label)["sharpe"], reference(x, 12)["sharpe"], kind="closed_form", what=f'sharpe_and_sortino({label}, 12)["sharpe"]')


@check("The Sortino ratios, over all months", concept="port.sortino",
       feedback="The downside deviation is the root mean square of min(e, 0) over every month, the gains counted as zeros, "
       "with no ddof: dividing by the number of losing months alone overstates it.")
def sortinos(s):
    for label, x in (("manager_a", A), ("manager_b", B)):
        expect.close(result(s, x, label)["sortino"], reference(x, 12)["sortino"], kind="closed_form", what=f'sharpe_and_sortino({label}, 12)["sortino"]')


@check("Any frequency", category="edge", concept="port.sortino",
       feedback="Annualise by the square root of the periods per year you are given: 252 for daily returns.")
def daily(s):
    x = [0.001, -0.002, 0.0015, 0.0005, -0.001, 0.002]
    got = s.call("sharpe_and_sortino", x, 252)
    expect.close(got["sortino"], reference(x, 252)["sortino"], kind="closed_form", what='sharpe_and_sortino(daily, 252)["sortino"]')
