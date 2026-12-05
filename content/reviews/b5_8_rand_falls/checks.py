import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
LOSSES = (-_fx[_fx["currency"] == "ZAR"].set_index("date")["usd_per_unit"].pct_change().dropna()).to_numpy()


def reference(x, years, qt=0.95):
    u = np.quantile(x, qt)
    y = x[x > u] - u
    c, _, sigma = stats.genpareto.fit(y, floc=0)
    q = 1 - 1 / (252 * years)
    tail = lambda v: len(y) / len(x) * stats.genpareto.sf(v - u, c, 0, sigma)
    return u + sigma / c * ((len(x) / len(y) * (1 - q)) ** (-c) - 1), tail, q


@check("The rand's once-a-decade fall", concept="stat.peaks_over_threshold",
       feedback="Threshold at the 95% quantile, exceedances strictly above it, genpareto.fit with floc=0, and the value "
       "at risk with n the number of losses and N_u the number of exceedances.")
def rand(s):
    want, tail, q = reference(LOSSES, 10)
    got = s.call("once_in", LOSSES, 10)
    expect.close(got, want, rel=1e-6, what="once_in(rand_losses, 10)")
    expect.close(tail(got), 1 - q, rel=1e-4, what="the fitted tail probability beyond once_in(rand_losses, 10)")


@check("Other horizons and thresholds", category="edge", concept="stat.tail_index",
       feedback="The level is 1 - 1 / (252 x years), and the threshold the quantile you are given.")
def other(s):
    for years, qt in ((1, 0.95), (50, 0.9)):
        want, _, _ = reference(LOSSES, years, qt)
        expect.close(s.call("once_in", LOSSES, years, qt), want, rel=1e-6, what=f"once_in(rand_losses, {years}, {qt})")


@check("A known fat tail", concept="stat.tail_index",
       feedback="On Student t losses the formula should land near the true quantile; check the signs and the counts.")
def known(s):
    x = stats.t.rvs(4, size=20_000, random_state=np.random.default_rng(20261248)) * 0.01
    got = s.call("once_in", x, 4)
    expect.true(abs(got - stats.t.ppf(1 - 1 / 1008, 4) * 0.01) < 0.012, f"once_in(t(4) losses, 4) gave {got:.4f}, far from the true quantile.")
