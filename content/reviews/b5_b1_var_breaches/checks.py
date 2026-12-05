import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_r = _level.pct_change().dropna()
VAR = -(_r.iloc[:261].mean() + _r.iloc[:261].std(ddof=1) * stats.norm.ppf(0.01))
LOSSES = -_r.iloc[261:].to_numpy()


def reference(losses, var, level=0.99):
    n, x = len(losses), int(np.count_nonzero(np.asarray(losses) > var))
    lr = -2 * (stats.binom.logpmf(x, n, 1 - level) - (stats.binom.logpmf(x, n, x / n) if x else 0.0))
    return x, n * (1 - level), lr, stats.chi2.sf(lr, 1)


def agree(s, losses, var, label):
    got = s.call("kupiec", losses, var)
    x, e, lr, p = reference(losses, var)
    expect.equal(int(got["breaches"]), x, what=f'kupiec({label})["breaches"]')
    expect.close(got["expected"], e, kind="closed_form", what=f'kupiec({label})["expected"]')
    expect.close(got["lr"], lr, rel=1e-9, what=f'kupiec({label})["lr"]')
    expect.close(got["p_value"], p, rel=1e-6, what=f'kupiec({label})["p_value"]')


@check("The index's value at risk, tested", concept="stat.model_comparison",
       feedback="Breaches are losses strictly above the value at risk; the likelihood ratio compares p = 0.01 with the "
       "observed share, on one degree of freedom.")
def index(s):
    agree(s, LOSSES, VAR, "later losses, var")


@check("No breaches", category="edge", concept="stat.model_comparison",
       feedback="With no breaches the x log(x / n) term is zero, and the ratio is still finite.")
def none(s):
    agree(s, np.full(300, 0.001), 0.05, "300 small losses, 0.05")


@check("Losses equal to the value at risk are not breaches", category="edge", concept="stat.model_comparison",
       feedback="A breach is a loss strictly greater than the value at risk.")
def equal(s):
    agree(s, np.r_[np.full(10, 0.02), np.linspace(-0.01, 0.019, 190)], 0.02, "losses equal to the value at risk")
