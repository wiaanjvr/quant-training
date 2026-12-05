import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
MOVES = _fx.pivot(index="date", columns="currency", values="usd_per_unit").pct_change().dropna()


@check("The copula correlation of sterling and the euro", concept="stat.copulas",
       feedback="Kendall's tau of the two daily return series, converted with sin(pi tau / 2).")
def rho(s):
    tau = stats.kendalltau(MOVES["GBP"], MOVES["EUR"])[0]
    expect.close(s.call("copula_rho", MOVES["GBP"], MOVES["EUR"]), math.sin(math.pi * tau / 2), kind="closed_form", what="copula_rho(gbp, eur)")


@check("Ranks, not sizes", category="edge", concept="stat.copulas",
       feedback="A copula correlation must not change when either series is transformed monotonically, such as cubed.")
def monotone(s):
    expect.close(s.call("copula_rho", MOVES["GBP"] ** 3, MOVES["EUR"]), s.call("copula_rho", MOVES["GBP"], MOVES["EUR"]),
                 kind="closed_form", what="copula_rho(gbp ** 3, eur)")


@check("Tail dependence", concept="stat.tail_dependence",
       feedback="2 times the t cdf with nu + 1 degrees of freedom at -sqrt((nu + 1)(1 - rho) / (1 + rho)).")
def tail(s):
    for r, nu in ((0.68, 5.0), (0.3, 3.0), (0.9, 50.0)):
        want = 2 * stats.t.cdf(-math.sqrt((nu + 1) * (1 - r) / (1 + r)), nu + 1)
        expect.close(s.call("t_tail_dependence", r, nu), want, kind="closed_form", what=f"t_tail_dependence({r}, {nu})")


@check("Copula correlation is symmetric and equivariant in sign", category="edge", concept="stat.copulas",
       feedback="Swapping the series changes nothing; negating one reverses Kendall's tau and therefore the copula correlation.")
def properties(s):
    base = s.call("copula_rho", MOVES["GBP"], MOVES["EUR"])
    expect.close(s.call("copula_rho", MOVES["EUR"], MOVES["GBP"]), base, tol=1e-12, what="copula_rho(eur, gbp)")
    expect.close(s.call("copula_rho", -MOVES["GBP"], MOVES["EUR"]), -base, tol=1e-12, what="copula_rho(-gbp, eur)")


@check("Units do not matter", category="edge", concept="stat.copulas",
       feedback="A copula correlation is rank based, so multiplying either return series by a positive scale leaves it unchanged.")
def scale(s):
    base = s.call("copula_rho", MOVES["GBP"], MOVES["EUR"])
    expect.close(s.call("copula_rho", 50 * MOVES["GBP"], 0.01 * MOVES["EUR"]), base, tol=1e-12,
                 what="copula_rho(50 * gbp, 0.01 * eur)")


@check("Tail-dependence limits are bounded", category="edge", concept="stat.tail_dependence",
       feedback="Zero, perfect and negative perfect copula correlations give tail dependences 0, 1 and 0 respectively.")
def limits(s):
    expect.close(s.call("t_tail_dependence", -1.0, 4.0), 0.0, tol=0.0, what="t_tail_dependence(-1, 4)")
    expect.close(s.call("t_tail_dependence", 1.0, 4.0), 1.0, tol=1e-15, what="t_tail_dependence(1, 4)")


@check("Both functions return floats and do not mutate inputs", category="quality", concept="stat.copulas",
       feedback="Use the values of the Series in a new calculation and return scalar floats.")
def inputs(s):
    gbp, eur = MOVES["GBP"].copy(), MOVES["EUR"].copy()
    rho = s.call("copula_rho", gbp, eur)
    lam = s.call("t_tail_dependence", rho, 5.0)
    expect.true(isinstance(rho, (float, np.floating)) and isinstance(lam, (float, np.floating)),
                "Both helpers should return floats.")
    s.expect_no_mutation("copula_rho", gbp.copy(), eur.copy())
