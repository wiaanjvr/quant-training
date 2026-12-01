import numpy as np
import pandas as pd

from qcheck import check, expect


def daily(s):
    return pd.read_csv("index.csv", index_col="date")["level"].pct_change().dropna()


@check("h set to 5 or more")
def e1(s):
    h = s.var("h")
    expect.true(isinstance(h, (int, np.integer)) and h >= 5, "Set `h = 5` (a whole number of days) and run.")


@check("shuffled_kurtosis from shuffled paths")
def e2(s):
    k = float(s.var("shuffled_kurtosis"))
    expect.true(-0.5 < k < 1.8, f"`shuffled_kurtosis` is {k:.2f}. Average the excess kurtosis of the 5-day returns "
                "over 100 shuffled paths; one shuffle on its own is noisy.")


@check("calm_vol and turbulent_vol by regime")
def e3(s):
    r = daily(s)
    reg = pd.read_csv("regimes.csv", index_col="date")["regime"].reindex(r.index)
    expect.close(s.var("calm_vol"), float(r[reg == "calm"].std() * np.sqrt(252)), tol=1e-3, what="calm_vol")
    expect.close(s.var("turbulent_vol"), float(r[reg == "high_volatility"].std() * np.sqrt(252)), tol=1e-3, what="turbulent_vol")


@check("levered returns")
def e4(s):
    r = daily(s)
    got = np.asarray(s.var("levered"), dtype=float)
    expect.true(got.shape == r.shape, "`levered` should have one value per daily return.")
    expect.close(float(np.std(got, ddof=1)), float(1.5 * r.std()), tol=1e-9, what="levered.std()")
