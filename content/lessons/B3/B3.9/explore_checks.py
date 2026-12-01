import numpy as np
import pandas as pd

from qcheck import check, expect


def excess():
    r = pd.read_csv("oriel_record.csv")
    return r["fund_return"] - r["benchmark_return"]


@check("exponential no-skill months")
def e1(s):
    expect.true("exponential" in s.source and s.has("means"), "Replace the normal draws with `rng.exponential(sd, size=(10_000, n)) - sd`.")


@check("lag1")
def e2(s):
    expect.close(s.var("lag1"), float(excess().autocorr()), tol=1e-9, what="lag1")


@check("honest_se")
def e3(s):
    x = excess()
    rho = float(x.autocorr())
    want = float(x.std() / np.sqrt(len(x)) * np.sqrt((1 + rho) / (1 - rho)))
    expect.close(s.var("honest_se"), want, tol=1e-9, what="honest_se")


@check("a histogram of the means")
def e4(s):
    import matplotlib.pyplot as plt

    bars = sum(len(ax.patches) for n in plt.get_fignums() for ax in plt.figure(n).axes)
    expect.true(bars > 5, "Draw the histogram with `sns.histplot(means, stat=\"density\")`.")
