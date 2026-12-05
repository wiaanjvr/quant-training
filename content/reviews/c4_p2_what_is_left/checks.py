import math

from qcheck import check, expect, short

FUNDS = {"Merrion Global Leaders": {"vol": 0.15, "r2": 0.96, "alpha": 0.012, "years": 8},
         "Tarrant Emerging Value": {"vol": 0.24, "r2": 0.70, "alpha": 0.045, "years": 3},
         "Ormond Dividend Growth": {"vol": 0.12, "r2": 0.90, "alpha": 0.008, "years": 12}}


def result(s, funds):
    got = s.call("leftover", funds)
    expect.true(isinstance(got, dict) and set(got) == set(funds) and all(isinstance(v, dict) for v in got.values()),
                f"`leftover(funds)` should return a dict from each fund's name to a dict, but it returned {short(got)}.")
    return got


@check("The residual volatility", concept="port.factor_models",
       feedback="R-squared is a share of variance: the unexplained variance is (1 - R-squared) times the variance, so the "
       "unexplained volatility is the volatility times the square root of (1 - R-squared).")
def residual(s):
    got = result(s, FUNDS)
    for name, f in FUNDS.items():
        expect.close(got[name]["residual_vol"], f["vol"] * math.sqrt(1 - f["r2"]), kind="closed_form", what=f'leftover(funds)["{name}"]["residual_vol"]')


@check("How precisely each alpha is known", concept="port.alpha",
       feedback="An alpha is an average of the residuals, so its standard error is about the residual volatility over "
       "the square root of the number of years.")
def alpha_se(s):
    got = result(s, FUNDS)
    for name, f in FUNDS.items():
        expect.close(got[name]["alpha_se"], f["vol"] * math.sqrt(1 - f["r2"]) / math.sqrt(f["years"]), kind="closed_form",
                     what=f'leftover(funds)["{name}"]["alpha_se"]')


@check("Any funds", category="edge", concept="port.factor_models",
       feedback="Nothing about these three funds may be written into the function; a fund the factors explain "
       "completely has no residual volatility.")
def other(s):
    got = result(s, {"Index tracker": {"vol": 0.16, "r2": 1.0, "alpha": -0.001, "years": 5}})
    expect.close(got["Index tracker"]["residual_vol"], 0.0, tol=1e-12, what='leftover(...)["Index tracker"]["residual_vol"]')
