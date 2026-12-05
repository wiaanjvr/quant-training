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
